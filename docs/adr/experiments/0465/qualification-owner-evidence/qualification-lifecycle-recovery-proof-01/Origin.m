#import <AppKit/AppKit.h>
#include <dlfcn.h>
#include <time.h>
#include <unistd.h>

@interface Origin : NSObject <NSApplicationDelegate>
@property NSString *root;
@property NSTimer *timer;
@property BOOL registered;
@property BOOL powerRegistered;
@end
@implementation Origin
- (void)publish:(NSString *)name object:(id)object {
    NSData *data = [NSJSONSerialization dataWithJSONObject:object options:NSJSONWritingSortedKeys error:nil];
    NSString *path = [self.root stringByAppendingPathComponent:name];
    if ([[NSFileManager defaultManager] fileExistsAtPath:path]) _exit(73);
    if (![data writeToFile:path options:NSDataWritingAtomic error:nil]) _exit(74);
}
- (void)commands:(NSString *)name receipt:(NSString *)receipt {
    NSString *path = [self.root stringByAppendingPathComponent:name];
    NSArray *commands = [NSJSONSerialization JSONObjectWithData:[NSData dataWithContentsOfFile:path] options:0 error:nil];
    NSMutableArray *results = [NSMutableArray new];
    for (NSDictionary *command in commands) {
        NSTask *task = [NSTask new];
        task.executableURL = [NSURL fileURLWithPath:command[@"argv"][0]];
        task.arguments = [command[@"argv"] subarrayWithRange:NSMakeRange(1, [command[@"argv"] count] - 1)];
        NSString *log = command[@"log"];
        if ([[NSFileManager defaultManager] fileExistsAtPath:log]) _exit(73);
        [[NSFileManager defaultManager] createFileAtPath:log contents:nil attributes:nil];
        task.standardOutput = [NSFileHandle fileHandleForWritingAtPath:log];
        task.standardError = task.standardOutput;
        task.standardInput = [NSFileHandle fileHandleForReadingAtPath:@"/dev/null"];
        NSError *error = nil;
        BOOL launched = [task launchAndReturnError:&error];
        if (launched) [task waitUntilExit];
        [results addObject:@{@"argv":command[@"argv"], @"launched":@(launched),
            @"pid":@(task.processIdentifier), @"returncode":@(launched ? task.terminationStatus : -1),
            @"error":error ? error.description : @""}];
        if (!launched || task.terminationStatus) { [self publish:receipt object:results]; _exit(75); }
    }
    [self publish:receipt object:results];
}
- (void)applicationDidFinishLaunching:(NSNotification *)notification {
    NSArray *args = NSProcessInfo.processInfo.arguments;
    if (args.count != 2) _exit(64);
    self.root = args[1];
    pid_t (*responsible)(pid_t) = dlsym(RTLD_DEFAULT, "responsibility_get_pid_responsible_for_pid");
    if (!responsible) _exit(69);
    [self publish:@"origin-ready.json" object:@{@"pid":@(getpid()), @"ppid":@(getppid()),
        @"responsible_pid":@(responsible(getpid())), @"time_s":@([NSDate date].timeIntervalSince1970)}];
    self.timer = [NSTimer scheduledTimerWithTimeInterval:0.05 target:self selector:@selector(tick:) userInfo:nil repeats:YES];
}
- (void)tick:(NSTimer *)timer {
    NSFileManager *files = NSFileManager.defaultManager;
    if (!self.registered && [files fileExistsAtPath:[self.root stringByAppendingPathComponent:@"register"]]) {
        self.registered = YES;
        [self commands:@"commands.json" receipt:@"origin-registered.json"];
    }
    if (!self.powerRegistered && [files fileExistsAtPath:[self.root stringByAppendingPathComponent:@"register-power"]]) {
        self.powerRegistered = YES;
        [self commands:@"power-commands.json" receipt:@"origin-power-registered.json"];
    }
    if ([files fileExistsAtPath:[self.root stringByAppendingPathComponent:@"quit"]]) {
        [self publish:@"origin-terminating.json" object:@{@"pid":@(getpid()), @"time_s":@([NSDate date].timeIntervalSince1970)}];
        [NSApp terminate:nil];
    }
}
@end
int main(int argc, const char *argv[]) {
    @autoreleasepool {
        NSApplication *app = NSApplication.sharedApplication;
        Origin *origin = [Origin new]; app.delegate = origin; [app run];
    }
    return 0;
}
