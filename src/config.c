//---------------------------------------------------------------------------
// File name:   config.c
//---------------------------------------------------------------------------
#include "launchelf.h"
#include "config_private.h"
#include "gui_colors.h"
#include "init.h"
#include <stdbool.h>
#include <stdlib.h>


static const char LK_ID[SETTING_LK_COUNT][10] = {
	"auto",
	"Circle",
	"Cross",
	"Square",
	"Triangle",
	"L1",
	"R1",
	"L2",
	"R2",
	"L3",
	"R3",
	"Start",
	"Select",  //Predefined for "CONFIG"
	"Left",
	"Right",
	"ESR",
	"OSDSYS"};

char PathPad[MAX_PATH_PAD][MAX_PATH];
SETTING *setting = NULL;
static SETTING *tmpsetting;

static int configStrDisplayWidth(const char *s)
{
	int width = 0;
	const unsigned char *p = (const unsigned char *)s;

	if (p == NULL)
		return 0;

	while (*p != '\0') {
		if (*p == 0xFF && p[1] != '\0') {
			width += 2;
			p += 2;
		} else if (*p < 0x80) {
			width += 1;
			p += 1;
		} else if ((*p & 0xE0) == 0xC0 && (p[1] & 0xC0) == 0x80) {
			width += 2;
			p += 2;
		} else if ((*p & 0xF0) == 0xE0 && (p[1] & 0xC0) == 0x80 && (p[2] & 0xC0) == 0x80) {
			width += 2;
			p += 3;
		} else if ((*p & 0xF8) == 0xF0 && (p[1] & 0xC0) == 0x80 && (p[2] & 0xC0) == 0x80 && (p[3] & 0xC0) == 0x80) {
			width += 2;
			p += 4;
		} else {
			width += 1;
			p += 1;
		}
	}

	return width;
}

void configFormatLabelValue(char *dst, size_t dst_size, const char *label, const char *value)
{
	int prefix_len;
	int value_len;

	if (dst_size == 0)
		return;
	prefix_len = snprintf(dst, dst_size, "  %s: ", label ? label : "");
	if (prefix_len < 0 || prefix_len >= (int)dst_size) {
		dst[dst_size - 1] = '\0';
		return;
	}

	value_len = (int)dst_size - prefix_len - 1;
	if (value_len < 0)
		value_len = 0;
	snprintf(dst + prefix_len, dst_size - prefix_len, "%.*s", value_len, value ? value : "");
}

void configFormatLabelValueAligned(char *dst, size_t dst_size, const char *label, const char *value, int label_width)
{
	int prefix_len;
	int value_len;
	int pad_spaces;
	int label_len;

	if (dst_size == 0)
		return;
	if (label_width < 0)
		label_width = 0;

	label_len = configStrDisplayWidth(label);
	pad_spaces = label_width - label_len;
	if (pad_spaces < 0)
		pad_spaces = 0;

	prefix_len = snprintf(dst, dst_size, "  %s: %*s", label ? label : "", pad_spaces, "");
	if (prefix_len < 0 || prefix_len >= (int)dst_size) {
		dst[dst_size - 1] = '\0';
		return;
	}

	value_len = (int)dst_size - prefix_len - 1;
	if (value_len < 0)
		value_len = 0;
	snprintf(dst + prefix_len, dst_size - prefix_len
