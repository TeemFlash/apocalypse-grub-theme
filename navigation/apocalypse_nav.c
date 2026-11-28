/* SPDX-License-Identifier: GPL-3.0-or-later */
#include "grub_abi.h"

static const char module_name[]
    __attribute__((section(".modname"), used, aligned(1))) = "apocalypse_nav";
static const char module_dependencies[]
    __attribute__((section(".moddeps"), used, aligned(1))) = "normal\0gfxmenu";
static const char module_license[]
    __attribute__((section(".module_license"), used, aligned(1))) = "LICENSE=GPLv3+";

struct input_hook {
    struct input_hook *next;
    struct grub_term_input *term;
    int (*getkey)(struct grub_term_input *term);
};

static struct input_hook *inputs;
static grub_err_t (*original_gfxmenu)(int, grub_menu_t, int);

static int
horizontal_key(struct grub_term_input *term)
{
    struct input_hook *input;
    for (input = inputs; input; input = input->next) {
        if (input->term == term) {
            int key = input->getkey(term);
            if (key == GRUB_TERM_KEY_LEFT)
                return GRUB_TERM_KEY_UP;
            if (key == GRUB_TERM_KEY_RIGHT)
                return GRUB_TERM_KEY_DOWN;
            return key;
        }
    }
    return GRUB_TERM_NO_KEY;
}

static void
restore_inputs(void *data __attribute__((unused)))
{
    while (inputs) {
        struct input_hook *input = inputs;
        inputs = input->next;
        if (input->term->getkey == horizontal_key)
            input->term->getkey = input->getkey;
        grub_free(input);
    }
}

static void
ignore_value(int value __attribute__((unused)), void *data __attribute__((unused)))
{
}

static void
ignore_event(void *data __attribute__((unused)))
{
}

static int
is_apocalypse(void)
{
    const char *enabled = grub_env_get("apocalypse_navigation");
    const char *theme = grub_env_get("theme");
    const char *prefix = grub_env_get("prefix");
    size_t length;
    if (!enabled || grub_strcmp(enabled, "1") || !theme || !prefix)
        return 0;
    length = grub_strlen(prefix);
    return !grub_strncmp(theme, prefix, length)
        && !grub_strcmp(theme + length, "/themes/apocalypse/theme.txt");
}

static grub_err_t
horizontal_menu(int entry, grub_menu_t menu, int nested)
{
    struct grub_term_input *term;
    struct grub_menu_viewer *viewer;
    struct input_hook *input;
    grub_err_t error;

    if (!original_gfxmenu)
        return GRUB_ERR_BAD_MODULE;
    /* normal_exit can refresh the menu once before leaving without menu_fini. */
    if (grub_normal_exit_level)
        return GRUB_ERR_NONE;
    if (!is_apocalypse())
        return original_gfxmenu(entry, menu, nested);
    if (inputs)
        return GRUB_ERR_NONE;

    viewer = grub_malloc(sizeof(*viewer));
    if (!viewer)
        return grub_errno;
    for (term = grub_term_inputs; term; term = term->next) {
        input = grub_malloc(sizeof(*input));
        if (!input) {
            restore_inputs(NULL);
            grub_free(viewer);
            return grub_errno;
        }
        input->term = term;
        input->getkey = term->getkey;
        input->next = inputs;
        inputs = input;
    }

    error = original_gfxmenu(entry, menu, nested);
    if (error) {
        restore_inputs(NULL);
        grub_free(viewer);
        return error;
    }

    viewer->next = NULL;
    viewer->data = NULL;
    viewer->set_chosen_entry = ignore_value;
    viewer->print_timeout = ignore_value;
    viewer->clear_timeout = ignore_event;
    viewer->fini = restore_inputs;
    grub_menu_register_viewer(viewer);
    for (input = inputs; input; input = input->next)
        input->term->getkey = horizontal_key;
    return GRUB_ERR_NONE;
}

GRUB_MOD_INIT(apocalypse_nav)
{
    original_gfxmenu = grub_gfxmenu_try_hook;
    if (!original_gfxmenu) {
        grub_env_unset("apocalypse_navigation_loaded");
        grub_errno = GRUB_ERR_BAD_MODULE;
        return;
    }
    grub_gfxmenu_try_hook = horizontal_menu;
    if (grub_env_set("apocalypse_navigation_loaded", "1")
            || grub_env_export("apocalypse_navigation_loaded")) {
        grub_gfxmenu_try_hook = original_gfxmenu;
        grub_env_unset("apocalypse_navigation_loaded");
        return;
    }
    /* The installed callback must remain valid across console and menu visits. */
    grub_dl_ref(mod);
}

GRUB_MOD_FINI(apocalypse_nav)
{
    grub_env_unset("apocalypse_navigation_loaded");
    restore_inputs(NULL);
    if (grub_gfxmenu_try_hook == horizontal_menu)
        grub_gfxmenu_try_hook = original_gfxmenu;
}
