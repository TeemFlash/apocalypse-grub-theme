/* SPDX-License-Identifier: GPL-3.0-or-later */
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "../navigation/apocalypse_nav.c"

struct grub_term_input *grub_term_inputs;
grub_err_t grub_errno;
int grub_normal_exit_level;
grub_err_t (*grub_gfxmenu_try_hook)(int, grub_menu_t, int);

static const char *test_enabled = "1";
static const char *test_prefix = "(hd0,gpt1)/boot/grub";
static const char *test_theme = "(hd0,gpt1)/boot/grub/themes/apocalypse/theme.txt";
static struct grub_menu_viewer *test_viewer;
static int allocated, fail_after = -1, render_calls, render_error, pinned;
static int loaded_signal, exported_signal, fail_env_set, fail_env_export;

const char *grub_env_get(const char *name)
{
    if (!strcmp(name, "apocalypse_navigation")) return test_enabled;
    if (!strcmp(name, "theme")) return test_theme;
    if (!strcmp(name, "prefix")) return test_prefix;
    abort();
}

grub_err_t grub_env_set(const char *name, const char *value)
{
    assert(!strcmp(name, "apocalypse_navigation_loaded") && !strcmp(value, "1"));
    if (fail_env_set) return GRUB_ERR_OUT_OF_MEMORY;
    loaded_signal = 1;
    return 0;
}

grub_err_t grub_env_export(const char *name)
{
    assert(!strcmp(name, "apocalypse_navigation_loaded") && loaded_signal);
    if (fail_env_export) return GRUB_ERR_OUT_OF_MEMORY;
    exported_signal = 1;
    return 0;
}

void grub_env_unset(const char *name)
{
    assert(!strcmp(name, "apocalypse_navigation_loaded"));
    loaded_signal = exported_signal = 0;
}

void *grub_malloc(size_t size)
{
    if (fail_after == 0) {
        grub_errno = GRUB_ERR_OUT_OF_MEMORY;
        return NULL;
    }
    if (fail_after > 0) --fail_after;
    void *ptr = malloc(size);
    assert(ptr);
    ++allocated;
    return ptr;
}

void grub_free(void *ptr)
{
    if (ptr) --allocated;
    free(ptr);
}

int grub_strcmp(const char *a, const char *b) { return strcmp(a, b); }
int grub_strncmp(const char *a, const char *b, size_t size) { return strncmp(a, b, size); }
size_t grub_strlen(const char *s) { return strlen(s); }
uint64_t grub_dl_ref(grub_dl_t mod) { assert(mod); return ++pinned; }
void grub_menu_register_viewer(struct grub_menu_viewer *viewer)
{
    assert(!test_viewer);
    test_viewer = viewer;
}

static int original_key(struct grub_term_input *term)
{
    return *(int *)term->data;
}

static grub_err_t original_menu(int entry, grub_menu_t menu, int nested)
{
    assert(entry == 2 && menu == (grub_menu_t)1 && nested == 1);
    ++render_calls;
    return render_error;
}

static grub_err_t open_menu(void)
{
    return grub_gfxmenu_try_hook(2, (grub_menu_t)1, 1);
}

static void close_menu(void)
{
    assert(test_viewer);
    test_viewer->fini(test_viewer->data);
    grub_free(test_viewer);
    test_viewer = NULL;
    assert(!inputs && !allocated);
}

int main(void)
{
    int console_key = GRUB_TERM_KEY_RIGHT, serial_key = GRUB_TERM_KEY_LEFT;
    struct grub_term_input serial = {.name = "serial", .getkey = original_key, .data = &serial_key};
    struct grub_term_input console = {.next = &serial, .name = "console", .getkey = original_key, .data = &console_key};
    grub_term_inputs = &console;
    grub_gfxmenu_try_hook = original_menu;
    grub_mod_init((grub_dl_t)1);
    assert(pinned == 1 && loaded_signal && exported_signal);

    assert(open_menu() == 0 && render_calls == 1 && allocated == 3);
    assert(console.getkey(&console) == GRUB_TERM_KEY_DOWN);
    assert(serial.getkey(&serial) == GRUB_TERM_KEY_UP);
    const int untouched[] = {GRUB_TERM_KEY_UP, GRUB_TERM_KEY_DOWN, '\n', '\r', 'c', 'e', 27, 0, -1};
    for (size_t i = 0; i < sizeof(untouched) / sizeof(*untouched); ++i) {
        console_key = untouched[i];
        assert(console.getkey(&console) == untouched[i]);
    }
    assert(open_menu() == 0 && render_calls == 1 && allocated == 3);
    test_viewer->set_chosen_entry(1, NULL);
    test_viewer->print_timeout(15, NULL);
    test_viewer->clear_timeout(NULL);
    close_menu();
    console_key = GRUB_TERM_KEY_RIGHT;
    assert(console.getkey(&console) == GRUB_TERM_KEY_RIGHT);
    assert(serial.getkey(&serial) == GRUB_TERM_KEY_LEFT);
    assert(open_menu() == 0);
    close_menu();

    test_enabled = "0";
    assert(open_menu() == 0 && !test_viewer && !allocated);
    test_enabled = NULL;
    assert(open_menu() == 0 && !test_viewer);
    test_enabled = "1";
    test_theme = "/different/theme.txt";
    assert(open_menu() == 0 && !test_viewer);
    test_theme = NULL;
    assert(open_menu() == 0 && !test_viewer);
    test_theme = "(hd0,gpt1)/boot/grub/themes/apocalypse/theme.txt";
    test_prefix = NULL;
    assert(open_menu() == 0 && !test_viewer);
    test_prefix = "(hd0,gpt1)/boot/grub";
    grub_normal_exit_level = 1;
    int before = render_calls;
    assert(open_menu() == 0 && render_calls == before && !test_viewer);
    grub_normal_exit_level = 0;

    render_error = GRUB_ERR_BAD_MODULE;
    assert(open_menu() == GRUB_ERR_BAD_MODULE && !allocated && !test_viewer);
    assert(console.getkey == original_key && serial.getkey == original_key);
    render_error = 0;
    for (int i = 0; i < 3; ++i) {
        fail_after = i;
        assert(open_menu() == GRUB_ERR_OUT_OF_MEMORY);
        assert(!allocated && !test_viewer && !inputs);
        assert(console.getkey == original_key && serial.getkey == original_key);
    }
    fail_after = -1;
    grub_errno = 0;
    assert(open_menu() == 0);
    close_menu();
    grub_mod_fini();
    assert(grub_gfxmenu_try_hook == original_menu && !allocated && !loaded_signal);
    fail_env_set = 1;
    grub_mod_init((grub_dl_t)1);
    assert(grub_gfxmenu_try_hook == original_menu && !loaded_signal && pinned == 1);
    fail_env_set = 0;
    fail_env_export = 1;
    grub_mod_init((grub_dl_t)1);
    assert(grub_gfxmenu_try_hook == original_menu && !loaded_signal && pinned == 1);
    fail_env_export = 0;
    grub_gfxmenu_try_hook = NULL;
    grub_mod_init((grub_dl_t)1);
    assert(!grub_gfxmenu_try_hook && !loaded_signal && pinned == 1);
    assert(grub_errno == GRUB_ERR_BAD_MODULE);
    puts("Navigation lifecycle, key mapping, isolation and failure checks passed.");
    return 0;
}
