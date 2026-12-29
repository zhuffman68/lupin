/* Lupin's short-lived, independent WebKitGTK market reader. No game access. */
#include <gtk/gtk.h>
#include <webkit2/webkit2.h>
#include <glib-unix.h>
#include <stdio.h>
#include <string.h>
#include <unistd.h>
#include <sys/resource.h>
#include "listing_script.h"

#define MAX_DOCUMENT (8 * 1024 * 1024)
#define MARKET_URL "https://meso.watch/"
#define READ_DOCUMENT "JSON.stringify(window.MarketData?.doc || null)"
#define SELF_TEST "<!doctype html><meta charset=utf-8><script>" \
    "window.MarketData={doc:{lupinMarketSelfTest:true,text:'한글'}};</script>"

static GtkWidget *window;
static WebKitWebView *view;
static gboolean finished, evaluating, progressive;
static int exit_code = 1;
static char *listing_query;
static gboolean keep_item, waiting;
static guint deadline;
static const char *item_id;
static char command[43];
static size_t used;
static gboolean timed_out(gpointer unused);

static gboolean quit_loop(gpointer unused) {
    (void)unused;
    gtk_main_quit();
    return G_SOURCE_REMOVE;
}

static void finish(int code, const char *message) {
    if (finished) return;
    finished = TRUE;
    exit_code = code;
    if (message) fprintf(stderr, "%s\n", message);
    webkit_web_view_stop_loading(view);
    gtk_widget_destroy(window);
    g_timeout_add(80, quit_loop, NULL);
}

static void evaluated(GObject *object, GAsyncResult *result, gpointer unused) {
    (void)unused;
    GError *error = NULL;
    JSCValue *value = webkit_web_view_evaluate_javascript_finish(WEBKIT_WEB_VIEW(object), result, &error);
    evaluating = FALSE;
    if (error) { g_error_free(error); return; }
    if (!value) return;
    char *json = jsc_value_to_string(value);
    g_object_unref(value);
    if (!finished && json && strcmp(json, "null")) {
        size_t length = strlen(json);
        if (length > MAX_DOCUMENT || json[0] != '{' || !g_utf8_validate(json, -1, NULL)) {
            finish(12, "The market returned an invalid document.");
        } else if (fwrite(json, 1, length, stdout) != length || fputc('\n', stdout) == EOF || fflush(stdout)) {
            finish(13, "The market document could not be delivered.");
        } else if (!(listing_query && g_str_has_prefix(json, "{\"stage\":")) &&
                   !(progressive && g_str_has_prefix(json, "{\"preview\":"))) {
            if (keep_item) {
                waiting = TRUE;
                g_source_remove(deadline);
                deadline = g_timeout_add(55000, timed_out, NULL);
            } else finish(0, NULL);
        }
    }
    g_free(json);
}

static gboolean poll_document(gpointer unused) {
    (void)unused;
    if (finished) return G_SOURCE_REMOVE;
    if (!waiting && !evaluating) {
        evaluating = TRUE;
        webkit_web_view_evaluate_javascript(view, listing_query ? listing_query : READ_DOCUMENT, -1, NULL, NULL, NULL, evaluated, NULL);
    }
    return G_SOURCE_CONTINUE;
}

static gboolean timed_out(gpointer unused) {
    (void)unused;
    finish(20, "The market did not become ready before the deadline.");
    return G_SOURCE_REMOVE;
}

static gboolean next_shop(gint fd, GIOCondition condition, gpointer unused) {
    (void)unused;
    if (finished || !(condition & G_IO_IN)) {
        finish(0,NULL);
        return G_SOURCE_REMOVE;
    }
    ssize_t got = read(fd, command+used, sizeof(command)-used);
    if (got<=0 || !waiting) {
        finish(2,NULL);
        return G_SOURCE_REMOVE;
    }
    used+=(size_t)got;
    if (!memchr(command,'\n',used) && used<sizeof(command)) return G_SOURCE_CONTINUE;
    if (!valid_shop_command(command,used)) {
        finish(2,NULL);
        return G_SOURCE_REMOVE;
    }
    g_free(listing_query);
    static unsigned seq;
    listing_query=g_strdup_printf("if(window.__lupinSequence!==%u){window.__lupinSequence=%u;%s}"
        "window.__lupinRooms='%s';window.__lupinItem='%s';JSON.stringify(%s%s%s)",
        seq+1,seq+1,RESET_SHOP,command+used-21,item_id,SHOP_HEAD,command,SHOP_TAIL);
    ++seq;
    used=0;
    progressive=FALSE;
    waiting=FALSE;
    g_source_remove(deadline);
    deadline=g_timeout_add(20000,timed_out,NULL);
    poll_document(NULL);
    return G_SOURCE_CONTINUE;
}

static gboolean cancelled(gpointer unused) {
    (void)unused;
    finish(21, NULL);
    return G_SOURCE_REMOVE;
}

static gboolean permission(WebKitWebView *sender, WebKitPermissionRequest *request, gpointer unused) {
    (void)sender; (void)unused;
    webkit_permission_request_deny(request);
    return TRUE;
}

static WebKitWebView *new_window(WebKitWebView *sender, WebKitNavigationAction *action, gpointer unused) {
    (void)sender; (void)action; (void)unused;
    return NULL;
}

int main(int argc, char **argv) {
    gboolean self_test = FALSE;
    const char *listing_item = NULL, *seller = NULL, *rooms = NULL;
    for (int i = 1; i < argc; i++) {
        if (!strcmp(argv[i], "--self-test")) self_test = TRUE;
        else if (!strcmp(argv[i], "--listing-item") && i + 1 < argc) {
            listing_item=argv[++i];
            if (!valid_listing_item(listing_item)) return 2;
        }
        else if (!strcmp(argv[i], "--keep-item")) keep_item=TRUE;
        else if (!strcmp(argv[i], "--preview-rows")) progressive=TRUE;
        else if (!strcmp(argv[i], "--cached-rooms") && i+1<argc) {
            rooms=argv[++i];
            if (strlen(rooms)!=20 || strspn(rooms,"01")!=20) return 2;
        }
        else if (!strcmp(argv[i], "--shop-seller") && i+1<argc) {
            seller=argv[++i];
            if (!valid_shop_seller(seller)) return 2;
        }
        else if (!strcmp(argv[i], "--version")) { puts("Lupin market helper 1 (WebKitGTK)"); return 0; }
        else if (!strcmp(argv[i], "--profile") && i + 1 < argc) i++; /* GTK uses an ephemeral context. */
        else { fputs("Unknown market helper argument.\n", stderr); return 2; }
    }
    if ((rooms && !seller) || (seller && !listing_item && !self_test) || (progressive && (!listing_item || seller))) return 2;
    if (seller && !listing_item) listing_item="basil:04000014";
    if (keep_item && !listing_item) return 2;
    item_id=listing_item;
    if (seller) listing_query=g_strconcat("window.__lupinRooms='",rooms ? rooms : "",
                                       "';window.__lupinItem='",listing_item,"';JSON.stringify(",SHOP_HEAD,seller,SHOP_TAIL,")",NULL);
    else if (listing_item) listing_query=g_strconcat(progressive?"window.__lupinProgressive=true;JSON.stringify(":"JSON.stringify(",LISTING_SCRIPT_HEAD,listing_item,LISTING_SCRIPT_TAIL,")",NULL);
    /* Interactive tables share a fixed deadline with WebKit's worker
     * processes. Keep them below normal priority even on a busy desktop,
     * but reserve the lowest priority for bulk market refreshes. */
    (void)setpriority(PRIO_PROCESS, 0, listing_item ? 4 : 10);
    if (!gtk_init_check(NULL, NULL)) {
        fputs("A desktop connection is required for the market reader.\n", stderr);
        return 11;
    }
    WebKitWebContext *context = webkit_web_context_new_ephemeral();
    view = WEBKIT_WEB_VIEW(webkit_web_view_new_with_context(context));
    g_object_unref(context);
    WebKitSettings *settings = webkit_web_view_get_settings(view);
    webkit_settings_set_auto_load_images(settings, FALSE);
    webkit_settings_set_hardware_acceleration_policy(settings, WEBKIT_HARDWARE_ACCELERATION_POLICY_NEVER);
    if (listing_query) {
        /* The item and shop readers consume DOM fields, textContent and
         * inline pin coordinates. Avoid laying out the hidden market UI
         * each time the site appends another batch of offers. */
        WebKitUserStyleSheet *style = webkit_user_style_sheet_new(
            "body { display: none !important; }",
            WEBKIT_USER_CONTENT_INJECT_TOP_FRAME, WEBKIT_USER_STYLE_LEVEL_USER, NULL, NULL);
        webkit_user_content_manager_add_style_sheet(webkit_web_view_get_user_content_manager(view), style);
        webkit_user_style_sheet_unref(style);
    }
    g_signal_connect(view, "permission-request", G_CALLBACK(permission), NULL);
    g_signal_connect(view, "create", G_CALLBACK(new_window), NULL);
    window = gtk_offscreen_window_new();
    gtk_window_set_default_size(GTK_WINDOW(window), listing_query ? 1600 : 800, listing_query ? 1024 : 600);
    gtk_container_add(GTK_CONTAINER(window), GTK_WIDGET(view));
    gtk_widget_show_all(window); /* Offscreen container: no visible desktop window. */
    g_unix_signal_add(SIGTERM, cancelled, NULL);
    g_unix_signal_add(SIGINT, cancelled, NULL);
    if (keep_item) g_unix_fd_add(STDIN_FILENO,G_IO_IN|G_IO_HUP|G_IO_ERR,next_shop,NULL);
    g_timeout_add(keep_item ? 100 : 200, poll_document, NULL);
    deadline=g_timeout_add(listing_item && !seller ? 60000 : 20000, timed_out, NULL);
    if (self_test) webkit_web_view_load_html(view, seller ? SHOP_SELF_TEST : listing_item ? LISTING_SELF_TEST : SELF_TEST, "about:blank");
    else if (listing_query) {
        gchar *key = g_uri_escape_string(listing_item, NULL, FALSE);
        gchar *url = g_strconcat(MARKET_URL, "?item=", key, NULL);
        webkit_web_view_load_uri(view, url);
        g_free(url);
        g_free(key);
    } else webkit_web_view_load_uri(view, MARKET_URL);
    gtk_main();
    g_free(listing_query);
    return exit_code;
}
