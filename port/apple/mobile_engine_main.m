/* Full original-engine entry through SDL's UIKit lifecycle. */
#import <Foundation/Foundation.h>
#import <TargetConditionals.h>
#if TARGET_OS_IOS
#import <UIKit/UIKit.h>
#import <AVFoundation/AVFoundation.h>
#include <SDL3/SDL.h>
#import <objc/runtime.h>
#endif
#include "mobile_game_paths.h"
#include "sdl_main.h"
#include <stdio.h>
#include <unistd.h>
#include <fcntl.h>
#include <sys/stat.h>
#include "mobile-engine-launch-config.h"
#if TARGET_OS_IOS
#include "launcher.h"
#else
#include "mac_session_log.h"
#endif
extern int tribes_mobile_engine_main(int,char **);
#if TB_STARSIEGE
#include "starsiege_paths.h"
#include "content_area.h"
/* Starsiege: Tribes, linked in as one object (scripts/starsiege/build_engine.py
   --platform device|simulator). Same process model as Tribes 2: one engine per
   launch, on the main thread inside SDL's UIKit application. */
extern int starsiege_mobile_engine_main(int,char **);
static int enter_starsiege(void) {
    NSURL *support=[NSFileManager.defaultManager URLForDirectory:NSApplicationSupportDirectory inDomain:NSUserDomainMask appropriateForURL:nil create:YES error:nil];
    if(!support){fprintf(stderr,"TribesPad: no app support directory\n");return 125;}
    NSString *gamedata=[NSBundle.mainBundle.resourcePath stringByAppendingPathComponent:@"GameData"];
    char *paths[5];
    if(!tb_starsiege_prepare_paths(gamedata.fileSystemRepresentation,[support.path stringByAppendingPathComponent:@"TribesPad"].fileSystemRepresentation,paths))return 125;
    if(chdir(paths[2])){perror("TribesPad Starsiege folder");return 125;}
    /* Test launches only (devicectl --environment-variables): a checks script
       the game runs two seconds in. Removed otherwise, so players never get one. */
    const char *route=getenv("STARSIEGE_ROUTE");
    if(route)[[NSString stringWithUTF8String:route] writeToFile:@"config/TribesPadRoute.cs" atomically:YES encoding:NSUTF8StringEncoding error:nil];
    else unlink("config/TribesPadRoute.cs");
    char *arguments[]={"StarsiegeEngine",paths[0],paths[1],paths[2],paths[3],NULL};
    /* Starsiege draws an 800x600 frame; the screen scales it up (content_area.m). */
    tb_content_fix_game_size(800,600);
    extern void tb_mobile_controls_install_starsiege(void);
    tb_mobile_controls_install_starsiege();
    fprintf(stderr,"TribesPad: entering Starsiege: Tribes\n");
    return starsiege_mobile_engine_main(5,arguments);
}
#endif
#if TB_VENGEANCE
#include "vengeance_paths.h"
#include "content_area.h"
/* Tribes: Vengeance, linked in as one object (scripts/vengeance/build_engine.py
   --platform device|simulator), the same process model as the other two. */
extern int vengeance_mobile_engine_main(int,char **);
static int enter_vengeance(void) {
    extern void tb_launcher_show_loading(const char *);tb_launcher_show_loading("Tribes: Vengeance");
    NSURL *support=[NSFileManager.defaultManager URLForDirectory:NSApplicationSupportDirectory inDomain:NSUserDomainMask appropriateForURL:nil create:YES error:nil];
    if(!support){fprintf(stderr,"TribesPad: no app support directory\n");return 125;}
    NSString *gamedata=[NSBundle.mainBundle.resourcePath stringByAppendingPathComponent:@"GameData"];
    char *paths[6];
    if(!tb_vengeance_prepare_paths(gamedata.fileSystemRepresentation,[support.path stringByAppendingPathComponent:@"TribesPad"].fileSystemRepresentation,paths))return 125;
    if(chdir(paths[2])){perror("TribesPad Vengeance folder");return 125;}
    setenv("VENGEANCE_CONTENT",paths[4],1);
    /* Every ten seconds, frames drawn and the longest gap go to TribesPad.log,
       beside the game's own log (Program/Bin/tv_cd_dvd.log, map loads and their
       times), so a slow or stuck stretch shows when it began. */
    setenv("HALOPAD_TRACE_FRAMES","1",0);
    /* Test launches only: VENGEANCE_MAP (devicectl --environment-variables) starts
       on that map, as the game's own command line does. */
    char *map=getenv("VENGEANCE_MAP");
    /* -console makes the engine allow its console (Engine.dll sets
       Engine.Console bAllowed), which TribesPad's ··· menu types commands into. */
    char *arguments[]={"VengeanceEngine",paths[0],paths[1],paths[2],paths[3],map?map:"-console",map?"-console":NULL,NULL};
    /* The game draws a 4:3 frame at TribesPad's Resolution (vengeance_paths.m);
       the screen scales it up (content_area.m). */
    int width=1024,height=768;const char *display=getenv("VENGEANCE_DISPLAY");
    if(display)sscanf(display,"%dx%d",&width,&height);
    tb_content_fix_game_size(width,height);
    extern void tb_mobile_controls_install_vengeance(void);
    tb_mobile_controls_install_vengeance();
    fprintf(stderr,"TribesPad: entering Tribes: Vengeance\n");
    return vengeance_mobile_engine_main(map?7:6,arguments);
}
#endif
extern void tb_mobile_controls_install(void);
static int enter_engine(int argc,char **argv) {
    (void)argc;(void)argv;
#if TARGET_OS_IOS
    /* The game picker, before any engine or SDL window exists. */
    TBGame game=tb_launcher_run();
#if TB_STARSIEGE
    if(game==TBGameStarsiege)return enter_starsiege();
#endif
#if TB_VENGEANCE
    if(game==TBGameVengeance)return enter_vengeance();
#endif
    (void)game;
#endif
#if TB_BUNDLED_GAME_DATA
    char *launch_arguments[9];
    NSURL *support = [NSFileManager.defaultManager URLForDirectory:NSApplicationSupportDirectory
        inDomain:NSUserDomainMask appropriateForURL:nil create:YES error:nil];
    if (!support) { fprintf(stderr,"TribesPad: no app support directory\n"); return 125; }
    NSString *storage = [support.path stringByAppendingPathComponent:@"TribesPad"];
    /* iOS: resourcePath is the bundle itself. Mac: Contents/Resources. */
    NSString *resources = [NSBundle.mainBundle.resourcePath stringByAppendingPathComponent:@"GameData"];
    if (!tb_mobile_prepare_paths(resources.fileSystemRepresentation, storage.fileSystemRepresentation, launch_arguments)) return 125;
    const char *launch_workdir = storage.fileSystemRepresentation;
#endif
    if(chdir(launch_workdir)){perror("TribesPad working directory");return 125;}
    fprintf(stderr,"TribesPad iPad: entering full checked original engine\n");
    fprintf(stderr,"TribesPad iPad: GPU elapsed-time profiling unavailable; original pre-sample scheduling estimate retained\n");
    tb_mobile_controls_install();
    return tribes_mobile_engine_main(8,launch_arguments);
}
#if TARGET_OS_IOS
/* Apps built with the iOS 27 SDK must use the scene lifecycle (Info.plist
   declares one window scene with TBSceneDelegate). SDL 3.2 still creates its
   windows with -initWithFrame:, outside any scene, and its launch window
   exists before the scene connects. Attach such windows to the window scene,
   now if it is connected or when it connects. Windows UIKit creates for a
   scene already have one and are left alone. */
static IMP tb_window_init_frame;
static NSHashTable<UIWindow *> *tb_unattached_windows;
static UIWindowScene *tb_window_scene;
static id tb_window_init_in_scene(UIWindow *self,SEL cmd,CGRect frame) {
    self=((id(*)(id,SEL,CGRect))tb_window_init_frame)(self,cmd,frame);
    if(self&&!self.windowScene){if(tb_window_scene)self.windowScene=tb_window_scene;else [tb_unattached_windows addObject:self];}
    return self;
}
@interface TBSceneDelegate:UIResponder<UIWindowSceneDelegate>
@end
@implementation TBSceneDelegate
-(void)scene:(UIScene *)scene willConnectToSession:(UISceneSession *)session options:(UISceneConnectionOptions *)options {
    (void)session;(void)options;if(![scene isKindOfClass:UIWindowScene.class])return;
    tb_window_scene=(UIWindowScene *)scene;
    for(UIWindow *window in tb_unattached_windows.allObjects)if(!window.windowScene)window.windowScene=tb_window_scene;
    [tb_unattached_windows removeAllObjects];
}
@end
static void tb_adopt_window_scene(void) {
    tb_unattached_windows=[NSHashTable weakObjectsHashTable];
    Method m=class_getInstanceMethod(UIWindow.class,@selector(initWithFrame:));
    tb_window_init_frame=method_setImplementation(m,(IMP)tb_window_init_in_scene);
}
/* iPadOS also delivers game controller buttons (B, Menu) as UIKit presses,
   which SDL turns into Escape and Return. TribesPad maps the controller
   itself (mobile_controls.m), so SDL's view only receives keyboard presses. */
static IMP tb_presses[4];
static NSSet<UIPress *> *tb_keyboard_presses(NSSet<UIPress *> *presses){
    return [presses objectsPassingTest:^BOOL(UIPress *press,BOOL *stop){(void)stop;return press.key!=nil;}];
}
#define TB_PRESS_FILTER(n) static void tb_press_##n(id self,SEL cmd,NSSet<UIPress *> *presses,UIPressesEvent *event){ \
    NSSet *keys=tb_keyboard_presses(presses);if(keys.count)((void(*)(id,SEL,NSSet *,UIPressesEvent *))tb_presses[n])(self,cmd,keys,event);}
TB_PRESS_FILTER(0) TB_PRESS_FILTER(1) TB_PRESS_FILTER(2) TB_PRESS_FILTER(3)
static void tb_filter_controller_presses(void){
    Class view=NSClassFromString(@"SDL_uikitview");if(!view)return;
    SEL selectors[4]={@selector(pressesBegan:withEvent:),@selector(pressesEnded:withEvent:),@selector(pressesCancelled:withEvent:),@selector(pressesChanged:withEvent:)};
    IMP filters[4]={(IMP)tb_press_0,(IMP)tb_press_1,(IMP)tb_press_2,(IMP)tb_press_3};
    for(int i=0;i<4;i++){Method m=class_getInstanceMethod(view,selectors[i]);if(m)tb_presses[i]=method_setImplementation(m,filters[i]);}
}
/* OpenAL drives CoreAudio directly and never chooses an audio session, so iOS
   used its default, which the silent switch mutes, and the library's input
   probe could move output to the earpiece. Play game audio through the
   speaker like other games (and HaloPad): Playback, mixed with other audio,
   reactivated after interruptions such as calls. */
static void tb_audio_session(void) {
    /* SDL also manages the session when the game opens an SDL audio device.
       Without this hint it picks PlayAndRecord for a microphone, which routes
       output to the earpiece. */
    SDL_SetHint(SDL_HINT_AUDIO_CATEGORY,"playback");
    AVAudioSession *session=AVAudioSession.sharedInstance;NSError *error=nil;
    if(![session setCategory:AVAudioSessionCategoryPlayback mode:AVAudioSessionModeDefault
        options:AVAudioSessionCategoryOptionMixWithOthers error:&error]||![session setActive:YES error:&error])
        NSLog(@"TribesPad audio session: %@",error.localizedDescription);
    [NSNotificationCenter.defaultCenter addObserverForName:AVAudioSessionInterruptionNotification object:session
        queue:NSOperationQueue.mainQueue usingBlock:^(NSNotification *note){
        if([note.userInfo[AVAudioSessionInterruptionTypeKey] unsignedIntegerValue]==AVAudioSessionInterruptionTypeEnded)
            [AVAudioSession.sharedInstance setActive:YES error:nil];}];
    // Report where sound goes once the game has set up its audio.
    dispatch_after(dispatch_time(DISPATCH_TIME_NOW,(int64_t)(45*NSEC_PER_SEC)),dispatch_get_main_queue(),^{
        AVAudioSession *s=AVAudioSession.sharedInstance;NSMutableArray *outs=[NSMutableArray new];
        for(AVAudioSessionPortDescription *p in s.currentRoute.outputs)[outs addObject:p.portType];
        NSLog(@"TribesPad audio route: category=%@ outputs=%@ volume=%.2f other_audio=%d",s.category,
            [outs componentsJoinedByString:@","],s.outputVolume,s.otherAudioPlaying);});
    // And which screens exist: an external display mirrors unless the app gives it its own scene.
    dispatch_after(dispatch_time(DISPATCH_TIME_NOW,(int64_t)(45*NSEC_PER_SEC)),dispatch_get_main_queue(),^{
        for(UIScene *scene in UIApplication.sharedApplication.connectedScenes)if([scene isKindOfClass:UIWindowScene.class]){
            UIScreen *screen=((UIWindowScene *)scene).screen;
            NSLog(@"TribesPad screen: role=%@ bounds=%@ native=%@ scale=%.1f mirrored=%d max_fps=%ld",scene.session.role,
                NSStringFromCGRect(screen.bounds),NSStringFromCGRect(screen.nativeBounds),screen.scale,screen.mirroredScreen!=nil,(long)screen.maximumFramesPerSecond);}
    });
}
/* SDL deactivates the session when the game closes its last SDL audio device,
   which also silences OpenAL. Called after every close (guest_sdl_backend.c). */
void tb_audio_session_restore(void) {
    AVAudioSession *session=AVAudioSession.sharedInstance;NSError *error=nil;
    if(![session setCategory:AVAudioSessionCategoryPlayback mode:AVAudioSessionModeDefault
        options:AVAudioSessionCategoryOptionMixWithOthers error:&error]||![session setActive:YES error:&error])
        NSLog(@"TribesPad audio session restore: %@",error.localizedDescription);
}
#endif
#if TARGET_OS_IOS
/* Opened from the Home Screen, the game's diagnostics (including the reason
   it stops) go to /dev/null. Keep them in Library/Logs/TribesPad.log, and the
   previous session in TribesPad.previous.log, so a crash can be explained.
   Under Xcode or devicectl --console, stderr stays on the console. */
static void tb_keep_log(void){
    struct stat err,null;
    if(fstat(STDERR_FILENO,&err)||stat("/dev/null",&null)||!S_ISCHR(err.st_mode)||err.st_rdev!=null.st_rdev)return;
    NSString *logs=[NSSearchPathForDirectoriesInDomains(NSLibraryDirectory,NSUserDomainMask,YES).firstObject stringByAppendingPathComponent:@"Logs"];
    [NSFileManager.defaultManager createDirectoryAtPath:logs withIntermediateDirectories:YES attributes:nil error:nil];
    NSString *log=[logs stringByAppendingPathComponent:@"TribesPad.log"];
    rename(log.fileSystemRepresentation,[logs stringByAppendingPathComponent:@"TribesPad.previous.log"].fileSystemRepresentation);
    int fd=open(log.fileSystemRepresentation,O_WRONLY|O_CREAT|O_TRUNC|O_APPEND,0644);
    if(fd<0)return;
    dup2(fd,STDERR_FILENO);close(fd);setvbuf(stderr,NULL,_IONBF,0);
    NSDictionary *info=NSBundle.mainBundle.infoDictionary;
    fprintf(stderr,"TribesPad %s (%s) on %s, iOS %s\n",[info[@"CFBundleShortVersionString"]?:@"dev" UTF8String],
        [info[@"CFBundleVersion"]?:@"0" UTF8String],UIDevice.currentDevice.model.UTF8String,UIDevice.currentDevice.systemVersion.UTF8String);
}
#else
/* On macOS, launcher_mac.m redirects stdout/stderr to ~/Library/Logs/TribesPad/TribesPad.log
   before execv. If TribesPadEngine is launched directly with stderr on /dev/null,
   open the same session log here. Always unbuffer stderr and record the app/OS header. */
static void tb_keep_log(void){
    struct stat err,null;
    if(!fstat(STDERR_FILENO,&err)&&!stat("/dev/null",&null)&&S_ISCHR(err.st_mode)&&err.st_rdev==null.st_rdev){
        NSString *logs=[NSSearchPathForDirectoriesInDomains(NSLibraryDirectory,NSUserDomainMask,YES).firstObject stringByAppendingPathComponent:@"Logs/TribesPad"];
        [NSFileManager.defaultManager createDirectoryAtPath:logs withIntermediateDirectories:YES attributes:nil error:nil];
        (void)tb_redirect_session_log_in_dir(logs.fileSystemRepresentation,"TribesPad");
    }
    setvbuf(stderr,NULL,_IONBF,0);
    NSDictionary *info=NSBundle.mainBundle.infoDictionary;
    fprintf(stderr,"TribesPad %s (%s) on macOS %s\n",[info[@"CFBundleShortVersionString"]?:@"dev" UTF8String],
        [info[@"CFBundleVersion"]?:@"0" UTF8String],NSProcessInfo.processInfo.operatingSystemVersionString.UTF8String);
}
#endif
int main(int argc,char **argv){
    tb_keep_log();
#if TARGET_OS_IOS
    tb_adopt_window_scene();
    tb_filter_controller_presses();
    tb_audio_session();
#endif
    return tribes_sdl_run_application(argc,argv,enter_engine);
}
