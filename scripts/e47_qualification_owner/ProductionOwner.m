#import <AppKit/AppKit.h>
#import <CommonCrypto/CommonDigest.h>
#include <dlfcn.h>
#include <libproc.h>
#include <unistd.h>

static NSString *digest(NSString *path) {
    NSData *data = [NSData dataWithContentsOfFile:path options:NSDataReadingMappedIfSafe error:nil];
    if (!data) return nil;
    unsigned char hash[CC_SHA256_DIGEST_LENGTH];
    CC_SHA256(data.bytes, (CC_LONG)data.length, hash);
    NSMutableString *text = [NSMutableString stringWithCapacity:64];
    for (unsigned int i=0; i<CC_SHA256_DIGEST_LENGTH; i++) [text appendFormat:@"%02x", hash[i]];
    return text;
}
@interface ProductionOwner : NSObject <NSApplicationDelegate>
@property NSTask *controller;
@property NSString *output;
@end
@implementation ProductionOwner
- (void)publish:(NSString *)name object:(id)object {
    NSString *path = [self.output stringByAppendingPathComponent:name];
    if ([[NSFileManager defaultManager] fileExistsAtPath:path]) _exit(73);
    NSData *data = [NSJSONSerialization dataWithJSONObject:object options:NSJSONWritingSortedKeys error:nil];
    if (![data writeToFile:path options:NSDataWritingAtomic error:nil]) _exit(74);
}
- (void)applicationDidFinishLaunching:(NSNotification *)notification {
    NSArray *args = NSProcessInfo.processInfo.arguments;
    if (args.count != 3 || ![digest(args[1]) isEqualToString:args[2]]) _exit(65);
    NSDictionary *intent = [NSJSONSerialization JSONObjectWithData:[NSData dataWithContentsOfFile:args[1]] options:0 error:nil];
    NSString *schema = intent[@"schema"];
    if (![schema isEqualToString:@"ariadna-finite-full-owner-intent-v1"] &&
        ![schema isEqualToString:@"ariadna-finite-science-owner-intent-v1"]) _exit(65);
    NSDictionary *binary = intent[@"pins"][@"native_binary"], *python = intent[@"pins"][@"python"], *script = intent[@"pins"][@"controller"];
    if (![binary[@"path"] isEqualToString:NSBundle.mainBundle.executablePath] || ![digest(binary[@"path"]) isEqualToString:binary[@"sha256"]]
        || ![digest(python[@"path"]) isEqualToString:python[@"sha256"]] || ![digest(script[@"path"]) isEqualToString:script[@"sha256"]]) _exit(65);
    self.output = intent[@"output"];
    pid_t (*responsible)(pid_t) = dlsym(RTLD_DEFAULT, "responsibility_get_pid_responsible_for_pid");
    if (!responsible || responsible(getpid()) != getpid() || getppid() != 1) _exit(69);
    self.controller = [NSTask new];
    self.controller.executableURL = [NSURL fileURLWithPath:python[@"path"]];
    self.controller.arguments = @[@"-IB",script[@"path"],@"supervise",args[1],args[2]];
    self.controller.standardInput = [NSFileHandle fileHandleForReadingAtPath:@"/dev/null"];
    NSString *stdoutPath = [self.output stringByAppendingPathComponent:@"controller.stdout"], *stderrPath = [self.output stringByAppendingPathComponent:@"controller.stderr"];
    if ([[NSFileManager defaultManager] fileExistsAtPath:stdoutPath] || [[NSFileManager defaultManager] fileExistsAtPath:stderrPath]) _exit(73);
    [[NSFileManager defaultManager] createFileAtPath:stdoutPath contents:nil attributes:nil];
    [[NSFileManager defaultManager] createFileAtPath:stderrPath contents:nil attributes:nil];
    self.controller.standardOutput = [NSFileHandle fileHandleForWritingAtPath:stdoutPath];
    self.controller.standardError = [NSFileHandle fileHandleForWritingAtPath:stderrPath];
    __weak ProductionOwner *weakSelf = self;
    self.controller.terminationHandler = ^(NSTask *task) {
        dispatch_async(dispatch_get_main_queue(), ^{
            ProductionOwner *owner = weakSelf;
            [owner publish:@"native-owner-terminal.json" object:@{@"owner_pid":@(getpid()),@"controller_pid":@(task.processIdentifier),
                @"termination_reason":@(task.terminationReason),@"termination_status":@(task.terminationStatus),@"time_s":@([NSDate date].timeIntervalSince1970)}];
            [NSApp terminate:nil];
        });
    };
    NSError *error = nil;
    if (![self.controller launchAndReturnError:&error]) _exit(75);
    [self publish:@"native-owner-ready.json" object:@{@"pid":@(getpid()),@"ppid":@(getppid()),@"responsible_pid":@(responsible(getpid())),
        @"controller_pid":@(self.controller.processIdentifier),@"intent_sha256":args[2],@"time_s":@([NSDate date].timeIntervalSince1970)}];
}
- (NSApplicationTerminateReply)applicationShouldTerminate:(NSApplication *)sender {
    return self.controller.running ? NSTerminateCancel : NSTerminateNow;
}
@end
int main(int argc, const char *argv[]) {
    @autoreleasepool {
        NSApplication *app = NSApplication.sharedApplication;
        ProductionOwner *owner = [ProductionOwner new]; app.delegate = owner; [app run];
    }
    return 0;
}
