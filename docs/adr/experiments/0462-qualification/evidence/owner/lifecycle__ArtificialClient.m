#import <AppKit/AppKit.h>
#include <unistd.h>

@interface Client : NSObject <NSApplicationDelegate>
@property NSString *root;
@property NSTimer *timer;
@end
@implementation Client
- (void)applicationDidFinishLaunching:(NSNotification *)notification {
    self.root = [NSProcessInfo processInfo].arguments[1];
    NSString *target = [NSProcessInfo processInfo].arguments[2];
    if (![target isEqualToString:@"-"]) {
        NSTask *task = [NSTask new];
        task.executableURL = [NSURL fileURLWithPath:@"/bin/launchctl"];
        task.arguments = @[@"kickstart", @"-p", target];
        NSString *log = [self.root stringByAppendingPathComponent:@"client-kickstart.log"];
        [[NSFileManager defaultManager] createFileAtPath:log contents:nil attributes:nil];
        task.standardOutput = [NSFileHandle fileHandleForWritingAtPath:log];
        task.standardError = task.standardOutput;
        [task launchAndReturnError:nil];
        [task waitUntilExit];
    }
    NSString *ready = [self.root stringByAppendingPathComponent:[NSString stringWithFormat:@"client-%d.ready", getpid()]];
    [[NSString stringWithFormat:@"%d\n",getpid()] writeToFile:ready atomically:YES encoding:NSUTF8StringEncoding error:nil];
    self.timer = [NSTimer scheduledTimerWithTimeInterval:0.05 target:self selector:@selector(tick:) userInfo:nil repeats:YES];
}
- (void)tick:(NSTimer *)timer {
    NSString *quit = [self.root stringByAppendingPathComponent:[NSString stringWithFormat:@"client-%d.quit", getpid()]];
    if ([[NSFileManager defaultManager] fileExistsAtPath:quit]) {
        [[NSString stringWithFormat:@"%d\n",getpid()] writeToFile:[self.root stringByAppendingPathComponent:[NSString stringWithFormat:@"client-%d.terminating",getpid()]] atomically:YES encoding:NSUTF8StringEncoding error:nil];
        [NSApp terminate:nil];
    }
}
@end
int main(int argc, const char *argv[]) {
    @autoreleasepool {
        NSApplication *app = [NSApplication sharedApplication];
        Client *client = [Client new];
        app.delegate = client;
        [app run];
    }
    return 0;
}
