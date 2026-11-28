/* SPDX-License-Identifier: GPL-3.0-or-later */
/* GRUB 2.16 x86_64-efi declarations, reduced from its public headers.
 * Copyright (C) 2002-2010 Free Software Foundation, Inc.
 * See README.md for the exact upstream sources and LICENSE for the terms.
 */
#ifndef APOCALYPSE_GRUB_ABI_H
#define APOCALYPSE_GRUB_ABI_H

#include <stddef.h>
#include <stdint.h>

typedef int grub_err_t;
typedef struct grub_dl *grub_dl_t;
typedef struct grub_menu *grub_menu_t;

enum {
    GRUB_ERR_NONE = 0,
    GRUB_ERR_BAD_MODULE = 2,
    GRUB_ERR_OUT_OF_MEMORY = 3
};

#define GRUB_TERM_NO_KEY 0
#define GRUB_TERM_KEY_LEFT  0x0080004b
#define GRUB_TERM_KEY_RIGHT 0x0080004d
#define GRUB_TERM_KEY_UP    0x00800048
#define GRUB_TERM_KEY_DOWN  0x00800050

struct grub_term_input {
    struct grub_term_input *next;
    struct grub_term_input **prev;
    const char *name;
    grub_err_t (*init)(struct grub_term_input *term);
    grub_err_t (*fini)(struct grub_term_input *term);
    int (*getkey)(struct grub_term_input *term);
    int (*getkeystatus)(struct grub_term_input *term);
    void *data;
};

struct grub_menu_viewer {
    struct grub_menu_viewer *next;
    void *data;
    void (*set_chosen_entry)(int entry, void *data);
    void (*print_timeout)(int timeout, void *data);
    void (*clear_timeout)(void *data);
    void (*fini)(void *data);
};

extern struct grub_term_input *grub_term_inputs;
extern grub_err_t grub_errno;
extern int grub_normal_exit_level;
extern grub_err_t (*grub_gfxmenu_try_hook)(int, grub_menu_t, int);
extern const char *grub_env_get(const char *name);
extern grub_err_t grub_env_set(const char *name, const char *value);
extern grub_err_t grub_env_export(const char *name);
extern void grub_env_unset(const char *name);
extern void *grub_malloc(size_t size);
extern void grub_free(void *ptr);
extern int grub_strcmp(const char *a, const char *b);
extern int grub_strncmp(const char *a, const char *b, size_t size);
extern size_t grub_strlen(const char *s);
extern void grub_menu_register_viewer(struct grub_menu_viewer *viewer);
extern uint64_t grub_dl_ref(grub_dl_t mod);

_Static_assert(sizeof(void *) == 8, "This module requires x86_64 GRUB");
_Static_assert(sizeof(struct grub_term_input) == 64, "GRUB input ABI changed");
_Static_assert(offsetof(struct grub_term_input, getkey) == 40, "GRUB input ABI changed");
_Static_assert(sizeof(struct grub_menu_viewer) == 48, "GRUB viewer ABI changed");

#define GRUB_MOD_INIT(name) \
    static void grub_mod_init(grub_dl_t mod) __attribute__((used)); \
    static void grub_mod_init(grub_dl_t mod)
#define GRUB_MOD_FINI(name) \
    static void grub_mod_fini(void) __attribute__((used)); \
    static void grub_mod_fini(void)

#endif
