/* Verify Starsiege controller polling fallback and focus-loss recovery:
 * 1. ss_controller_poll falls back to GCController.controllers when
 *    GCController.current is non-nil without an extendedGamepad.
 * 2. SDL_EVENT_WINDOW_FOCUS_LOST calls pad_release_all() so held controller
 *    buttons and zoom state never desync from cleared DirectInput keys/buttons. */
#import <Foundation/Foundation.h>
#import <GameController/GameController.h>
#import <objc/runtime.h>
#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>

#define PTROFS_64BIT 1
#include "../port/starsiege/starsiege_controller.h"

/* Mock GameController objects to test ss_controller_poll directly. */
@interface MockAxis : NSObject
@property(nonatomic) float value;
@end
@implementation MockAxis @end

@interface MockButton : NSObject
@property(nonatomic) float value;
@property(nonatomic, getter=isPressed) BOOL pressed;
@end
@implementation MockButton @end

@interface MockStick : NSObject
@property(nonatomic, strong) MockAxis *xAxis, *yAxis;
@property(nonatomic, strong) MockButton *up, *down, *left, *right;
@end
@implementation MockStick
- (instancetype)init {
    if ((self = [super init])) {
        _xAxis = [MockAxis new]; _yAxis = [MockAxis new];
        _up = [MockButton new]; _down = [MockButton new];
        _left = [MockButton new]; _right = [MockButton new];
    }
    return self;
}
@end

@interface MockGamepad : NSObject
@property(nonatomic, strong) MockStick *leftThumbstick, *rightThumbstick, *dpad;
@property(nonatomic, strong) MockButton *leftTrigger, *rightTrigger;
@property(nonatomic, strong) MockButton *buttonA, *buttonB, *buttonX, *buttonY;
@property(nonatomic, strong) MockButton *leftShoulder, *rightShoulder;
@property(nonatomic, strong) MockButton *leftThumbstickButton, *rightThumbstickButton;
@property(nonatomic, strong) MockButton *buttonMenu, *buttonOptions;
@end
@implementation MockGamepad
- (instancetype)init {
    if ((self = [super init])) {
        _leftThumbstick = [MockStick new]; _rightThumbstick = [MockStick new]; _dpad = [MockStick new];
        _leftTrigger = [MockButton new]; _rightTrigger = [MockButton new];
        _buttonA = [MockButton new]; _buttonB = [MockButton new];
        _buttonX = [MockButton new]; _buttonY = [MockButton new];
        _leftShoulder = [MockButton new]; _rightShoulder = [MockButton new];
        _leftThumbstickButton = [MockButton new]; _rightThumbstickButton = [MockButton new];
        _buttonMenu = [MockButton new]; _buttonOptions = [MockButton new];
    }
    return self;
}
@end

@interface MockController : NSObject
@property(nonatomic, strong) MockGamepad *extendedGamepad;
@end
@implementation MockController @end

static id MockCurrentController;
static NSArray *MockAllControllers;
static id FakeCurrent(id self, SEL _cmd) { (void)self; (void)_cmd; return MockCurrentController; }
static NSArray *FakeControllers(id self, SEL _cmd) { (void)self; (void)_cmd; return MockAllControllers; }

/* Test the real starsiege_input.c focus-loss + controller recovery in the same
   process using lightweight stubs for SDL/Win32/DirectInput support. */
#include "../port/starsiege/starsiege_input.c"

static unsigned char GuestMem[65536];
static int MockPlayState = 1;
static int MockPlayHook(void) { return MockPlayState; }
static int PendingFocusLost;
static int KeyEvents[256];
static int ButtonEvents[8];

static void ObserveKey(unsigned dik, int down) { if (dik < 256) KeyEvents[dik] = down ? 1 : -1; }
static void ObserveButton(unsigned b, int down) { if (b < 8) ButtonEvents[b] = down ? 1 : -1; }

void *tribes_native_lookup(uint32_t id) { (void)id; return (void *)0x1; }
void (*tribes_lookup(uint32_t address))(_cpu *) { (void)address; return NULL; }
uint32_t tribes_get_last_error(void) { return 0; }
uint32_t tribes_set_last_error(uint32_t v) { return v; }
uint32_t tribes_global_alloc(uint64_t b, uint32_t f, uint32_t s) { (void)b; (void)f; (void)s; return 0x1000; }
uint32_t tribes_global_free(uint64_t b, uint32_t a) { (void)b; (void)a; return 0; }
int tribes_module_define_native(uint64_t b, uint32_t a, const char *p, const TribesNativeExport *e, uint32_t c) { (void)b; (void)a; (void)p; (void)e; (void)c; return 1; }
uint32_t tribes_call_guest(_cpu *c, uint32_t t, uint32_t n, const uint32_t *a, uint32_t s) { (void)c; (void)t; (void)n; (void)a; (void)s; return 0; }
uint32_t tribes_sdl_poll_event(_cpu *cpu, uint32_t address) {
    if (!PendingFocusLost) return 0;
    PendingFocusLost = 0;
    unsigned char e[128] = {0};
    uint32_t type = SDL_EVENT_WINDOW_FOCUS_LOST;
    memcpy(e, &type, 4);
    memcpy((void *)(uintptr_t)(cpu->_pointer_offset + address), e, 128);
    return 1;
}
uint32_t tribes_sdl_set_window_relative_mouse_mode(_cpu *cpu, uint32_t token, uint32_t value) { (void)cpu; (void)token; (void)value; return 1; }
SDL_Window *tribes_sdl_native_window(uint32_t token) { (void)token; return NULL; }
bool SDL_GetWindowSize(SDL_Window *window, int *w, int *h) { (void)window; if (w) *w = 800; if (h) *h = 600; return true; }
bool SDL_HideCursor(void) { return true; }
uint32_t ss_sdl_window(void) { return 0; }
uint64_t ss_frames(void) { return 1; }
uint32_t ss_pointer_to_client(int32_t dx, int32_t dy, int32_t *cx, int32_t *cy) { (void)dx; (void)dy; *cx = 0; *cy = 0; return 0; }
uint32_t ss_window_client_size(uint64_t b, uint32_t w, int32_t *ww, int32_t *wh) { (void)b; (void)w; *ww = 800; *wh = 600; return 1; }
uint32_t tribes_post_message(uint64_t b, uint32_t w, uint32_t m, uint32_t wp, uint32_t lp) { (void)b; (void)w; (void)m; (void)wp; (void)lp; return 1; }

static void TestControllerFallback(void) {
    MockController *remote = [MockController new]; // extendedGamepad == nil
    MockController *xbox = [MockController new];
    xbox.extendedGamepad = [MockGamepad new];
    xbox.extendedGamepad.leftThumbstick.yAxis.value = 0.85f;
    xbox.extendedGamepad.rightTrigger.value = 0.9f;
    xbox.extendedGamepad.buttonA.pressed = YES;

    MockCurrentController = remote;
    MockAllControllers = @[remote, xbox];

    SsPad pad = {0};
    assert(ss_controller_poll(&pad) == 1);
    assert(pad.ly > 0.8f);
    assert(pad.rt > 0.8f);
    assert(pad.a == 1);

    // When no controller has an extendedGamepad, poll returns 0.
    MockAllControllers = @[remote];
    memset(&pad, 0, sizeof pad);
    assert(ss_controller_poll(&pad) == 0);
}

static void TestFocusLossResetsControllerState(void) {
    MockController *xbox = [MockController new];
    xbox.extendedGamepad = [MockGamepad new];
    MockCurrentController = xbox;
    MockAllControllers = @[xbox];

    ss_play_state_hook = MockPlayHook;
    ss_key_hook = ObserveKey;
    ss_button_hook = ObserveButton;

    _cpu cpu = {0};
    cpu._pointer_offset = (uint64_t)(uintptr_t)GuestMem;
    cpu._esp = 4096;

    // Hold forward (W), fire (RT), and toggle zoom (RS).
    xbox.extendedGamepad.leftThumbstick.yAxis.value = 1.0f;
    xbox.extendedGamepad.rightTrigger.value = 1.0f;
    xbox.extendedGamepad.rightThumbstickButton.pressed = YES;
    ss_input_pump(&cpu);
    assert(keys[0x11] == 0x80); // W down
    assert(buttons[0] == 0x80); // Fire down
    assert(zoomed == 1 && keys[0x12] == 0x80); // Zoom on

    // Release RS button while keeping W and RT held, then deliver FOCUS_LOST.
    xbox.extendedGamepad.rightThumbstickButton.pressed = NO;
    PendingFocusLost = 1;
    ss_input_pump(&cpu);
    assert(keys[0x11] == 0);
    assert(buttons[0] == 0);
    assert(zoomed == 0 && keys[0x12] == 0);
    assert(pad_held[PAD_W] == 0 && pad_button[0] == 0);

    // Next pump after focus returns: held controller inputs re-engage cleanly!
    memset(KeyEvents, 0, sizeof KeyEvents);
    memset(ButtonEvents, 0, sizeof ButtonEvents);
    ss_input_pump(&cpu);
    assert(keys[0x11] == 0x80 && KeyEvents[0x11] == 1);
    assert(buttons[0] == 0x80 && ButtonEvents[0] == 1);
}

int main(void) {
    @autoreleasepool {
        Class meta = object_getClass(GCController.class);
        Method cur = class_getClassMethod(GCController.class, @selector(current));
        Method all = class_getClassMethod(GCController.class, @selector(controllers));
        assert(cur && all);
        IMP origCur = method_setImplementation(cur, (IMP)FakeCurrent);
        IMP origAll = method_setImplementation(all, (IMP)FakeControllers);
        (void)meta;

        TestControllerFallback();
        TestFocusLossResetsControllerState();

        method_setImplementation(cur, origCur);
        method_setImplementation(all, origAll);
        printf("PASS: Starsiege controller fallback and focus-loss recovery\n");
    }
    return 0;
}
