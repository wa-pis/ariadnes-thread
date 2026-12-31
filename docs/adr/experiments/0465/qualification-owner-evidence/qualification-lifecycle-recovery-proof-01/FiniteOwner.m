#import <AppKit/AppKit.h>
#include <dlfcn.h>
#include <libproc.h>
#include <stdint.h>
#include <unistd.h>

@interface FiniteOwner : NSObject <NSApplicationDelegate>
@property NSString *root;
@property NSDictionary *policy;
@property NSDate *started;
@property NSDate *terminalSeen;
@property NSTimer *timer;
@property BOOL registered;
@property BOOL powerRegistered;
@property BOOL watchdogUsed;
@end
@implementation FiniteOwner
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
        pid_t (*responsible)(pid_t) = dlsym(RTLD_DEFAULT, "responsibility_get_pid_responsible_for_pid");
        pid_t childResponsible = launched && responsible ? responsible(task.processIdentifier) : -1;
        uint64_t coalitions[5] = {0};
        int coalitionBytes = launched ? proc_pidinfo(task.processIdentifier, 20, 0, coalitions, sizeof(coalitions)) : 0;
        if (launched) [task waitUntilExit];
        NSArray *allowed = command[@"allowed_returncodes"] ?: @[@0];
        BOOL accepted = launched && [allowed containsObject:@(task.terminationStatus)];
        [results addObject:@{@"argv":command[@"argv"], @"launched":@(launched),
            @"pid":@(task.processIdentifier), @"returncode":@(launched ? task.terminationStatus : -1),
            @"responsible_pid_immediate":@(childResponsible), @"coalition_bytes_immediate":@(coalitionBytes),
            @"coalitions_immediate":@[@(coalitions[0]), @(coalitions[1])],
            @"accepted":@(accepted), @"error":error ? error.description : @""}];
        if (!accepted) { [self publish:receipt object:results]; _exit(75); }
    }
    [self publish:receipt object:results];
}
- (void)applicationDidFinishLaunching:(NSNotification *)notification {
    NSArray *args = NSProcessInfo.processInfo.arguments;
    if (args.count != 2) _exit(64);
    self.root = args[1];
    self.policy = [NSJSONSerialization JSONObjectWithData:[NSData dataWithContentsOfFile:[self.root stringByAppendingPathComponent:@"owner-policy.json"]] options:0 error:nil];
    if (!self.policy) _exit(65);
    self.started = NSDate.date;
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
    NSString *terminal = self.policy[@"terminal_receipt"];
    if (self.registered && self.powerRegistered && [files fileExistsAtPath:terminal]) {
        if (!self.terminalSeen) {
            self.terminalSeen = NSDate.date;
            NSDictionary *receipt = [NSJSONSerialization JSONObjectWithData:[NSData dataWithContentsOfFile:terminal] options:0 error:nil];
            [self publish:@"owner-terminal-observed.json" object:@{@"pid":@(getpid()), @"time_s":@([NSDate date].timeIntervalSince1970), @"receipt":receipt ?: @{}, @"watchdog_used":@(self.watchdogUsed)}];
        }
        if (-self.terminalSeen.timeIntervalSinceNow >= 2.0) {
            [self commands:@"cleanup-commands.json" receipt:@"owner-cleanup.json"];
            [self publish:@"owner-completed.json" object:@{@"pid":@(getpid()), @"time_s":@([NSDate date].timeIntervalSince1970), @"watchdog_used":@(self.watchdogUsed)}];
            [NSApp terminate:nil];
        }
    }
    if (!self.watchdogUsed && -self.started.timeIntervalSinceNow > [self.policy[@"maximum_worker_seconds"] doubleValue]) {
        self.watchdogUsed = YES;
        [files createFileAtPath:self.policy[@"finish_marker"] contents:[NSData data] attributes:nil];
        [self publish:@"owner-watchdog.json" object:@{@"pid":@(getpid()), @"time_s":@([NSDate date].timeIntervalSince1970)}];
    }
    if (-self.started.timeIntervalSinceNow > [self.policy[@"maximum_owner_seconds"] doubleValue]) {
        [self commands:@"cleanup-commands.json" receipt:@"owner-timeout-cleanup.json"];
        [self publish:@"owner-timeout.json" object:@{@"pid":@(getpid()), @"time_s":@([NSDate date].timeIntervalSince1970)}];
        [NSApp terminate:nil];
    }
}
@end
int main(int argc, const char *argv[]) {
    @autoreleasepool {
        NSApplication *app = NSApplication.sharedApplication;
        FiniteOwner *origin = [FiniteOwner new]; app.delegate = origin; [app run];
    }
    return 0;
}
