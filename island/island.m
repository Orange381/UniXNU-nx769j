/*
 * island.m - NX769J dynamic island overlay for SpringBoard.
 *
 * Loaded into SpringBoard with DYLD_INSERT_LIBRARIES=... by the kernel's
 * nx769j-dyldinject hook. Draws a black pill at the top centre of the screen,
 * shaped like the iPhone 14 Pro island, and keeps it there.
 *
 * Configuration lives in /private/var/ngpu/island.plist (all keys optional):
 *   Enabled  bool    - false disables the pill (default true)
 *   CenterX  real    - horizontal centre in points, default screen centre
 *   Top      real    - distance from the top edge in points, default 12
 *   Width    real    - pill width, default 126
 *   Height   real    - pill height, default 37
 *   Radius   real    - corner radius, default 18.5
 *   Alpha    real    - pill opacity, default 1.0
 *   Sensor   bool    - draw the little camera dot on the right, default true
 *
 * A file /private/var/ngpu/island.off makes the pill stay away without
 * rebuilding anything, which is the emergency brake if this build misbehaves.
 *
 * Everything is defensive: if any step throws, the library simply does nothing
 * and SpringBoard keeps running. A black screen is worse than no island.
 */

#import <UIKit/UIKit.h>
#import <QuartzCore/QuartzCore.h>
#include <stdio.h>
#include <unistd.h>
#include <pthread.h>

static UIWindow *gIslandWindow = nil;
static UIView   *gIslandPill = nil;
static BOOL      gInstalled = NO;

static void
islandLog (const char *fmt, ...)
{
	va_list args;
	va_start (args, fmt);
	char line[512];
	vsnprintf (line, sizeof (line), fmt, args);
	va_end (args);
	printf ("NX769J ISLAND: %s\n", line);
}

/* --- configuration ------------------------------------------------------ */

typedef struct {
	BOOL   enabled;
	double centerX;      /* < 0 means screen centre */
	double top;
	double width;
	double height;
	double radius;
	double alpha;
	BOOL   sensor;
} islandConfig;

static islandConfig
islandReadConfig (void)
{
	islandConfig c = { YES, -1.0, 12.0, 126.0, 37.0, 18.5, 1.0, YES };

	@try {
		NSDictionary *plist = [NSDictionary dictionaryWithContentsOfFile:
		    @"/private/var/ngpu/island.plist"];
		if (plist) {
			id v;
			if ((v = plist[@"Enabled"]))  c.enabled = [v boolValue];
			if ((v = plist[@"CenterX"]))  c.centerX = [v doubleValue];
			if ((v = plist[@"Top"]))      c.top     = [v doubleValue];
			if ((v = plist[@"Width"]))    c.width   = [v doubleValue];
			if ((v = plist[@"Height"]))   c.height  = [v doubleValue];
			if ((v = plist[@"Radius"]))   c.radius  = [v doubleValue];
			if ((v = plist[@"Alpha"]))    c.alpha   = [v doubleValue];
			if ((v = plist[@"Sensor"]))   c.sensor  = [v boolValue];
		}
	} @catch (NSException *e) {
		islandLog ("config read threw: %s", e.reason.UTF8String ?: "?");
	}

	if ([[NSFileManager defaultManager] fileExistsAtPath:@"/private/var/ngpu/island.off"]) {
		c.enabled = NO;
	}
	return c;
}

/* --- the pill ----------------------------------------------------------- */

@interface NXIslandPill : UIView
@property (nonatomic) BOOL sensor;
@end

@implementation NXIslandPill

- (void)drawRect:(CGRect)rect
{
	CGRect bounds = self.bounds;
	UIBezierPath *pill = [UIBezierPath bezierPathWithRoundedRect:bounds
	                                                     cornerRadius:bounds.size.height / 2.0];
	[[UIColor blackColor] setFill];
	[pill fill];

	/* A faint inner highlight so the pill does not read as a flat rectangle
	 * on an OLED panel that is not quite black. */
	[[UIColor colorWithWhite:1.0 alpha:0.03] setStroke];
	pill.lineWidth = 0.5;
	[pill stroke];

	if (self.sensor) {
		CGFloat d = bounds.size.height * 0.30;
		CGRect dot = CGRectMake (CGRectGetMaxX (bounds) - d * 2.2,
		                         (bounds.size.height - d) / 2.0, d, d);
		UIBezierPath *sensor = [UIBezierPath bezierPathWithOvalInRect:dot];
		[[UIColor colorWithWhite:0.06 alpha:1.0] setFill];
		[sensor fill];
		[[UIColor colorWithWhite:0.16 alpha:1.0] setStroke];
		sensor.lineWidth = 0.5;
		[sensor stroke];
	}
}

@end

/* --- window plumbing ---------------------------------------------------- */

static UIWindowScene *
islandScene (void)
{
	UIApplication *app = UIApplication.sharedApplication;
	for (UIScene *scene in app.connectedScenes) {
		if (![scene isKindOfClass:[UIWindowScene class]]) {
			continue;
		}
		if (scene.activationState == UISceneActivationStateForegroundActive) {
			return (UIWindowScene *)scene;
		}
	}
	for (UIScene *scene in app.connectedScenes) {
		if ([scene isKindOfClass:[UIWindowScene class]]) {
			return (UIWindowScene *)scene;
		}
	}
	return nil;
}

static void
islandInstall (void)
{
	if (gInstalled) {
		return;
	}

	islandConfig c = islandReadConfig ();
	if (!c.enabled) {
		islandLog ("disabled by config, nothing to do");
		return;
	}

	UIScreen *screen = UIScreen.mainScreen;
	if (!screen) {
		islandLog ("no main screen yet");
		return;
	}
	CGRect full = screen.bounds;

	UIWindowScene *scene = islandScene ();
	UIWindow *window = nil;
	if (scene) {
		window = [[UIWindow alloc] initWithWindowScene:scene];
		window.frame = full;
	} else {
		window = [[UIWindow alloc] initWithFrame:full];
	}
	window.windowLevel = UIWindowLevelStatusBar + 100.0;
	window.backgroundColor = UIColor.clearColor;
	window.userInteractionEnabled = NO;
	window.opaque = NO;
	window.hidden = NO;

	UIViewController *root = [[UIViewController alloc] init];
	root.view.backgroundColor = UIColor.clearColor;
	root.view.userInteractionEnabled = NO;
	window.rootViewController = root;

	double centerX = c.centerX < 0 ? CGRectGetMidX (full) : c.centerX;
	CGRect frame = CGRectMake (centerX - c.width / 2.0, c.top, c.width, c.height);

	NXIslandPill *pill = [[NXIslandPill alloc] initWithFrame:frame];
	pill.sensor = c.sensor;
	pill.backgroundColor = UIColor.clearColor;
	pill.alpha = (CGFloat)c.alpha;
	pill.userInteractionEnabled = NO;
	pill.layer.cornerRadius = c.radius;
	pill.layer.cornerCurve = kCACornerCurveContinuous;
	pill.layer.masksToBounds = NO;

	[root.view addSubview:pill];
	[window makeKeyAndVisible];

	/* A slow breathing scale keeps it visibly alive while the rest of the
	 * port is being brought up, and proves the layer really is composited by
	 * the render server rather than painted once. */
	CABasicAnimation *breath = [CABasicAnimation animationWithKeyPath:@"transform.scale"];
	breath.fromValue = @1.0;
	breath.toValue = @1.025;
	breath.duration = 2.4;
	breath.autoreverses = YES;
	breath.repeatCount = HUGE_VALF;
	breath.timingFunction = [CAMediaTimingFunction functionWithName:
	    kCAMediaTimingFunctionEaseInEaseOut];
	[pill.layer addAnimation:breath forKey:@"nx-breath"];

	gIslandWindow = window;
	gIslandPill = pill;
	gInstalled = YES;

	islandLog ("installed pid %d screen %.0fx%.0f pill %.0fx%.0f at %.0f,%.0f scene %s",
	    getpid (), full.size.width, full.size.height,
	    frame.size.width, frame.size.height, frame.origin.x, frame.origin.y,
	    scene ? "yes" : "no");
}

/* SpringBoard needs a moment after launch before it has a scene; retry on the
 * main queue for a while instead of guessing a single delay. */
static void
islandInstallRetry (int attempt)
{
	if (gInstalled) {
		return;
	}
	if (attempt > 60) {
		islandLog ("gave up after 60 attempts");
		return;
	}
	@try {
		if (islandScene () != nil) {
			islandInstall ();
			return;
		}
	} @catch (NSException *e) {
		islandLog ("retry threw: %s", e.reason.UTF8String ?: "?");
	}
	dispatch_after (dispatch_time (DISPATCH_TIME_NOW, (int64_t)(0.5 * NSEC_PER_SEC)),
	    dispatch_get_main_queue (), ^{
		islandInstallRetry (attempt + 1);
	});
}

__attribute__((constructor))
static void
islandInit (void)
{
	islandLog ("library loaded in pid %d", getpid ());

	/* Never touch UIKit from the constructor thread; hop to the main queue. */
	dispatch_async (dispatch_get_main_queue (), ^{
		@try {
			islandInstallRetry (0);
		} @catch (NSException *e) {
			islandLog ("install threw: %s", e.reason.UTF8String ?: "?");
		}
	});
}
