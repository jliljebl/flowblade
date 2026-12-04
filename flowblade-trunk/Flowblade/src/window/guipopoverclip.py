"""
    Flowblade Movie Editor is a nonlinear video editor.
    Copyright 2023 Janne Liljeblad.

    This file is part of Flowblade Movie Editor <https://github.com/jliljebl/flowblade/>.

    Flowblade Movie Editor is free software: you can redistribute it and/or modify
    it under the terms of the GNU General Public License as published by
    the Free Software Foundation, either version 3 of the License, or
    (at your option) any later version.

    Flowblade Movie Editor is distributed in the hope that it will be useful,
    but WITHOUT ANY WARRANTY; without even the implied warranty of
    MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
    GNU General Public License for more details.

    You should have received a copy of the GNU General Public License
    along with Flowblade Movie Editor.  If not, see <http://www.gnu.org/licenses/>.
"""
from gi.repository import Gio, Gtk


import mlt7 as mlt
    
import copy

import animatedvalue
import appconsts
import callbackbridge
import guipopover
from editorstate import current_sequence
from editorstate import PROJECT
import mltfilters
import toolsintegration
import translations
import utils


# Kftool edit types, these match types in kftoolmode.py
VOLUME_KF_EDIT = 0
BRIGHTNESS_KF_EDIT = 1
PARAM_KF_EDIT = 2

_clip_popover = None
_clip_menu = None
_clip_monitor_section = None
_audio_submenu = None 
_markers_submenu = None
_markers_submenu_static_items = None
_reload_section = None
_edit_actions_menu = None
_tools_submenu = None
_edit_bottom_section = None
_compositor_section = None
_title_section = None
_generator_sub_menu = None
_generator_section = None

_audio_clip_popover = None
_audio_clip_menu = None
_audio_clip_monitor_section = None
_sync_section = None
_audio_mute_menu = None 
_audio_markers_submenu = None
_audio_markers_submenu_static_items = None
_audio_reload_section = None

_blank_clip_popover = None
_blank_clip_menu = None

_multi_clip_popover = None
_multi_clip_menu = None
_multi_audio_section = None
_multi_sync_section = None

_compositor_popover = None
_compositor_menu = None
 
_transition_popover = None
_transition_menu = None
_transition_audio_mute_menu = None 
_transition_softness_menu = None
 
_kftool_popover = None
_kftool_menu = None
_leading_submenu = None
_trailing_submenu = None
_params_submenu = None 
_snapping_submenu = None
 
_kf_select_popover = None
_kf_select_menu = None
 
_orphan_clip_popover = None
_orphan_clip_menu = None
  
# -------------------------------------------------- menuitems builder functions
def add_menu_action(menu, label, item_id, data, callback, active=True, app=None, shortcut_id=None, shortcut_txt=None):
    return guipopover.add_menu_action(menu, label, item_id, data, callback, active, app, shortcut_id, shortcut_txt)

def add_menu_action_check(menu, label, item_id, checked_state, msg_str, callback):
    return guipopover.add_menu_action_check(menu, label, item_id, checked_state, msg_str, callback)

def add_menu_action_radio(menu, label, item_id, target_variant):
    return guipopover.add_menu_action_radio(menu, label, item_id, target_variant)

def add_menu_action_all_items_radio(menu, items_data, item_id, selected_index, callback):
    return guipopover.add_menu_action_all_items_radio(menu, items_data, item_id, selected_index, callback)


# -------------------------------------------------- clip menus
def _orphan_clip_popover_show(widget, clip, track, x, y, callback):

    global _orphan_clip_popover, _orphan_clip_menu

    if _orphan_clip_menu == None:
        _orphan_clip_menu = guipopover.menu_clear_or_create(_clip_menu)

        section = Gio.Menu.new()
        add_menu_action(section, _("Restore Parent Media Item"), "clipmenu.restoreparentmediaitem",  ("restore_parent_media_item", None), callback)

        _orphan_clip_menu.append_section(None, section)

    rect = guipopover.create_rect(x, y)
    _orphan_clip_popover = guipopover.new_mouse_popover(widget, _orphan_clip_menu, rect, Gtk.PositionType.TOP)

def clip_popover_menu_show(widget, clip, track, x, y, callback):
    if clip.is_orphan:
        _orphan_clip_popover_show(widget, clip, track, x, y, callback)
        return
    
    if clip.is_blanck_clip:
        callbackbridge.movemodes_select_clip(track.id, track.clips.index(clip))
        blank_clip_popover_menu_show(widget, clip, track, x, y, callback)
        return

    if hasattr(clip, "rendered_type"):
        transition_popover_menu_show(widget, clip, track, x, y, callback)
        return

    global _clip_popover, _clip_menu, _clip_monitor_section, _audio_submenu, _markers_submenu, \
    _markers_submenu_static_items, _reload_section, _edit_actions_menu, \
    _tools_submenu, _title_section, _compositor_section, _generator_section, _generator_sub_menu

    if _clip_menu == None:
        _clip_menu = guipopover.menu_clear_or_create(_clip_menu)
        
        _clip_monitor_section = Gio.Menu.new()
        _fill_clip_monitor_section(_clip_monitor_section, clip, track, callback)
        _clip_menu.append_section(None, _clip_monitor_section)

        audio_section = Gio.Menu.new()
        _audio_submenu = Gio.Menu.new()
        _fill_audio_menu(_audio_submenu, clip, track, callback)
        audio_section.append_submenu(_("Audio Edit"), _audio_submenu)
        _clip_menu.append_section(None, audio_section)

        _generator_section = Gio.Menu.new()
        _generator_sub_menu = Gio.Menu.new()
        _fill_generator_render_section(_generator_sub_menu, clip, callback)
        _fill_generator_section(_generator_section, clip, callback)
        _clip_menu.append_section(None, _generator_section)
        
        clip_data_section = Gio.Menu.new()
        properties_submenu = _get_properties_submenu(callback)
        clip_data_section.append_submenu(_("Properties"), properties_submenu)
        _markers_submenu = Gio.Menu.new()
        _markers_submenu_static_items = Gio.Menu.new()
        _fill_markers_menu(_markers_submenu, _markers_submenu_static_items, clip, callback)
        markers_section_all = Gio.Menu.new()
        markers_section_all.append_section(None, _markers_submenu)
        markers_section_all.append_section(None, _markers_submenu_static_items)
        clip_data_section.append_submenu(_("Markers"), markers_section_all)
        add_menu_action(clip_data_section, _("Clip Info"), "clipmenu.openinmonitor.clipinfo",  ("clip_info", None), callback)
        _clip_menu.append_section(None, clip_data_section)

        _compositor_section = Gio.Menu.new()
        _fill_compositors_section(_compositor_section, clip, track, callback)
        _clip_menu.append_section(None, _compositor_section)
        
        _reload_section = Gio.Menu.new()
        _fill_reload_section(_reload_section, clip, callback)
        _clip_menu.append_section(None, _reload_section)

        edit_section = Gio.Menu.new()
        _edit_actions_menu = Gio.Menu.new()
        _fill_edit_actions_menu(_edit_actions_menu, clip, track, callback)
        edit_section.append_submenu(_("Edit"), _edit_actions_menu)
        select_menu = Gio.Menu.new()
        _fill_select_menu(select_menu, callback)
        edit_section.append_submenu(_("Select"), select_menu)
        _tools_submenu = Gio.Menu.new()
        _fill_tool_integration_menu(_tools_submenu, clip, callback)
        edit_section.append_submenu(_("Slow Motion"), _tools_submenu)
        _clip_menu.append_section(None, edit_section)

        filters_section = Gio.Menu.new()
        add_filter_menu = Gio.Menu.new()
        _fill_filters_menus(add_filter_menu, callback, "add_filter", "clipmenu.addfilter.")
        filters_section.append_submenu(_("Add Filter"), add_filter_menu)
        add_menu_action(filters_section, _("Clear Filters"), "clipmenu.clearfilters",  ("clear_filters", None), callback, True, None, "clear_filters")
        _clip_menu.append_section(None, filters_section)

        filters_copy_section = Gio.Menu.new()
        clone_sub_menu = Gio.Menu.new()
        _fill_clone_filters_menu(clone_sub_menu, callback, False, False)
        filters_copy_section.append_submenu(_("Clone Filter"), clone_sub_menu)
        add_menu_action(filters_copy_section, _("Copy Filters"), "clipmenu.copyfilters",  ("copy_filters", None), callback, True, None, "copyaction")
        add_menu_action(filters_copy_section, _("Paste Filters"), "clipmenu.pastefilters",  ("paste_filters", None), callback, True, None, "pastefiltersaction")
        _clip_menu.append_section(None, filters_copy_section)

        _title_section = Gio.Menu.new()
        _fill_title_section(_title_section, clip, callback)
        _clip_menu.append_section(None, _title_section)

        edit_bottom_section = Gio.Menu.new()
        add_menu_action(edit_bottom_section, _("Edit Filters"), "clipmenu.openineditor",  ("open_in_editor", None), callback)
        _clip_menu.append_section(None, edit_bottom_section)

    else: # Menu items with possible state changes need to recreated.
        guipopover.menu_clear_or_create(_clip_monitor_section)
        _fill_clip_monitor_section(_clip_monitor_section, clip, track, callback)

        guipopover.menu_clear_or_create(_audio_submenu)
        _fill_audio_menu(_audio_submenu, clip, track,  callback)

        guipopover.menu_clear_or_create(_markers_submenu)
        guipopover.menu_clear_or_create(_markers_submenu_static_items)
        _fill_markers_menu(_markers_submenu, _markers_submenu_static_items, clip, callback)

        guipopover.menu_clear_or_create(_compositor_section)
        _fill_compositors_section(_compositor_section, clip, track, callback)
        
        guipopover.menu_clear_or_create(_reload_section)
        _fill_reload_section(_reload_section, clip, callback)

        guipopover.menu_clear_or_create(_edit_actions_menu)
        _fill_edit_actions_menu(_edit_actions_menu, clip, track, callback)

        guipopover.menu_clear_or_create(_tools_submenu)
        _fill_tool_integration_menu(_tools_submenu, clip, callback)
        
        guipopover.menu_clear_or_create(_title_section)
        _fill_title_section(_title_section, clip, callback)

        guipopover.menu_clear_or_create(_generator_sub_menu)
        _fill_generator_render_section(_generator_sub_menu, clip, callback)

        guipopover.menu_clear_or_create(_generator_section)
        _fill_generator_section(_generator_section, clip, callback)
        
    rect = guipopover.create_rect(x, y)
    _clip_popover = guipopover.new_mouse_popover(widget, _clip_menu, rect, Gtk.PositionType.TOP)

def audio_clip_popover_menu_show(widget, clip, track, x, y, callback):
    if clip.is_blanck_clip:
        callbackbridge.movemodes_select_clip(track.id, track.clips.index(clip))
        blank_clip_popover_menu_show(widget, clip, track, x, y, callback)
        return
        
    global _audio_clip_popover, _audio_clip_menu, _sync_section, _audio_mute_menu, _audio_reload_section,\
    _audio_markers_submenu, _audio_markers_submenu_static_items, _audio_clip_monitor_section

    if _audio_clip_menu == None:
        _audio_clip_menu = guipopover.menu_clear_or_create(_audio_clip_menu)

        _audio_clip_monitor_section = Gio.Menu.new()
        _fill_audio_clip_monitor_section(_audio_clip_monitor_section, clip, track, callback)
        _audio_clip_menu.append_section(None, _audio_clip_monitor_section)
        
        _sync_section = Gio.Menu.new()
        _fill_audio_clip_sync_section(_sync_section, clip, callback)
        _audio_clip_menu.append_section(None, _sync_section)

        mute_section = Gio.Menu.new()
        _audio_mute_menu = Gio.Menu.new()
        _fill_audio_mute_menu(_audio_mute_menu, clip, callback)
        mute_section.append_submenu(_("Mute"), _audio_mute_menu)
        _audio_clip_menu.append_section(None, mute_section)

        clip_data_section = Gio.Menu.new()
        properties_submenu = _get_properties_submenu(callback, True)
        clip_data_section.append_submenu(_("Properties"), properties_submenu)
        _audio_markers_submenu = Gio.Menu.new()
        _audio_markers_submenu_static_items = Gio.Menu.new()
        _fill_markers_menu(_audio_markers_submenu, _audio_markers_submenu_static_items, clip, callback, True)
        markers_section_all = Gio.Menu.new()
        markers_section_all.append_section(None, _audio_markers_submenu)
        markers_section_all.append_section(None, _audio_markers_submenu_static_items)
        clip_data_section.append_submenu(_("Markers"), markers_section_all)
        _audio_clip_menu.append_section(None, clip_data_section)

        _audio_reload_section = Gio.Menu.new()
        _fill_reload_section(_audio_reload_section, clip, callback)
        _audio_clip_menu.append_section(None, _audio_reload_section)
        
        edit_section = Gio.Menu.new()
        select_menu = Gio.Menu.new()
        _fill_select_menu(select_menu, callback, True)
        edit_section.append_submenu(_("Select"), select_menu)
        edit_actions_menu = Gio.Menu.new()
        _fill_audio_edit_actions_menu(edit_actions_menu, callback)
        edit_section.append_submenu(_("Edit"), edit_actions_menu)
        _audio_clip_menu.append_section(None, edit_section)

        filters_section = Gio.Menu.new()
        audio_filters_menu = Gio.Menu.new()
        _fill_audio_filters_add_menu_item(audio_filters_menu, callback)
        filters_section.append_submenu(_("Add Filter"), audio_filters_menu)
        clone_sub_menu = Gio.Menu.new()
        _fill_clone_filters_menu(clone_sub_menu, callback, False, True)
        filters_section.append_submenu(_("Clone Filter"), clone_sub_menu)
        add_menu_action(filters_section, _("Clear Filters"), "audioclipmenu.clearfilters",  ("clear_filters", None), callback, True, None, "clear_filters")
        add_menu_action(filters_section, _("Paste Filters"), "audioclipmenu.pastefilters",  ("paste_filters", None), callback, True, None, "pastefiltersaction")
        _audio_clip_menu.append_section(None, filters_section)

        edit_bottom_section = Gio.Menu.new()
        add_menu_action(edit_bottom_section, _("Edit Filters"), "audioclipmenu.openineditor",  ("open_in_editor", None), callback)
        _audio_clip_menu.append_section(None, edit_bottom_section)
        
    else:
        guipopover.menu_clear_or_create(_audio_clip_monitor_section)
        _fill_audio_clip_monitor_section(_audio_clip_monitor_section, clip, track, callback)

        guipopover.menu_clear_or_create(_sync_section)
        _fill_audio_clip_sync_section(_sync_section, clip, callback)

        guipopover.menu_clear_or_create(_audio_mute_menu)
        _fill_audio_mute_menu(_audio_mute_menu, clip, callback)

        guipopover.menu_clear_or_create(_audio_markers_submenu)
        guipopover.menu_clear_or_create(_audio_markers_submenu_static_items)
        _fill_markers_menu(_audio_markers_submenu, _audio_markers_submenu_static_items, clip, callback, True)
        
    rect = guipopover.create_rect(x, y)
    _audio_clip_popover = guipopover.new_mouse_popover(widget, _audio_clip_menu, rect, Gtk.PositionType.TOP)

def blank_clip_popover_menu_show(widget, clip, track, x, y, callback):
    global _blank_clip_popover, _blank_clip_menu

    if _blank_clip_menu == None:
        _blank_clip_menu = guipopover.menu_clear_or_create(_blank_clip_menu)

        strecth_section = Gio.Menu.new()
        add_menu_action(strecth_section, _("Stretch Prev Clip to Cover"), "blankclipmenu.coverwithprev",  ("cover_with_prev", None), callback)
        add_menu_action(strecth_section, _("Stretch Next Clip to Cover"), "blankclipmenu.coverwithnext",  ("cover_with_next", None), callback)
        _blank_clip_menu.append_section(None, strecth_section)

        delete_section = Gio.Menu.new()
        add_menu_action(delete_section, _("Delete"), "blankclipmenu.deleteblank",  ("delete_blank", None), callback)
        _blank_clip_menu.append_section(None, delete_section)

    rect = guipopover.create_rect(x, y)
    _blank_clip_popover = guipopover.new_mouse_popover(widget, _blank_clip_menu, rect, Gtk.PositionType.TOP)

def multi_clip_popover_menu_show(widget, clip, track, x, y, callback):
    if hasattr(clip, "rendered_type"):
        transition_popover_menu_show(widget, clip, track, x, y, callback)
        return

    global _multi_clip_popover, _multi_clip_menu, _multi_audio_section, _multi_sync_section

    if _multi_clip_menu == None:
        _multi_clip_menu = guipopover.menu_clear_or_create(_multi_clip_menu)

        _multi_audio_section = Gio.Menu.new()
        _fill_multi_audio_section(_multi_audio_section, clip, track, callback)
        _multi_clip_menu.append_section(None, _multi_audio_section)

        _multi_sync_section = Gio.Menu.new()
        _fill_multi_sync_section(_multi_sync_section, clip, track, callback)
        _multi_clip_menu.append_section(None, _multi_sync_section)
            
        container_section = Gio.Menu.new()
        add_menu_action(container_section, _("Create Container Clip From Selected Clips"), "multiclipmenu.createmulticompound",  ("create_multi_compound", None), callback)
        _multi_clip_menu.append_section(None, container_section)

        filters_section = Gio.Menu.new()
        add_filter_menu = Gio.Menu.new()
        _fill_filters_menus(add_filter_menu, callback, "add_filter_multi", "multiclipmenu.addfilter.")
        filters_section.append_submenu(_("Add Filter"), add_filter_menu)
        clone_sub_menu = Gio.Menu.new()
        _fill_clone_filters_menu(clone_sub_menu, callback, True, False)
        filters_section.append_submenu(_("Clone Filter"), clone_sub_menu)
        add_menu_action(filters_section, _("Clear Filters"), "multiclipmenu.clearfilters",  ("clear_filters", None), callback, True, None, "clear_filters")
        add_menu_action(filters_section, _("Paste Filters"), "multiclipmenu.pastefilters",  ("paste_filters", None), callback, True, None, "pastefiltersaction")
        _multi_clip_menu.append_section(None, filters_section)

        delete_section = Gio.Menu.new()
        add_menu_action(delete_section, _("Delete"), "multiclipmenu.delete",  ("delete", None), callback)
        add_menu_action(delete_section, _("Lift"), "multiclipmenu.lift",  ("lift", None), callback)
        add_menu_action(delete_section, _("Ripple Delete Selection Range"), "multiclipmenu.ripplerange",  ("ripplerangeselection", None), callback)
        _multi_clip_menu.append_section(None, delete_section)

        mark_section = Gio.Menu.new()
        add_menu_action(mark_section, _("Mark Selection Range"), "multiclipmenu.markselectionrange",  ("mark_selection_range", None), callback)
        _multi_clip_menu.append_section(None, mark_section)
    
    else: # Menu items with possible state changes need to recreated.
        guipopover.menu_clear_or_create(_multi_audio_section)
        _fill_multi_audio_section(_multi_audio_section, clip, track, callback)
        guipopover.menu_clear_or_create(_multi_sync_section)
        _fill_multi_sync_section(_multi_sync_section, clip, track, callback)
        
    rect = guipopover.create_rect(x, y)
    _multi_clip_popover = guipopover.new_mouse_popover(widget, _multi_clip_menu, rect, Gtk.PositionType.TOP)

def compositor_popover_menu_show(widget, x, y, compositor, callback):
    global _compositor_popover, _compositor_menu

    if _compositor_menu == None:
        _compositor_menu = guipopover.menu_clear_or_create(_compositor_menu)

        open_section = Gio.Menu.new()
        add_menu_action(open_section, _("Open In Compositor Editor"), "compositorclipmenu.open",  "open in editor", callback)
        _compositor_menu.append_section(None, open_section)

        sync_section = Gio.Menu.new()
        add_menu_action(sync_section, _("Sync with Origin Clip"), "compositorclipmenu.sync",  "sync with origin", callback)
        _compositor_menu.append_section(None, sync_section)

        delete_section = Gio.Menu.new()
        add_menu_action(delete_section, _("Delete"), "compositorclipmenu.delete",  "delete", callback)
        _compositor_menu.append_section(None, delete_section)

    rect = guipopover.create_rect(x, y)
    _compositor_popover = guipopover.new_mouse_popover(widget, _compositor_menu, rect, Gtk.PositionType.TOP)

def transition_popover_menu_show(widget, clip, track, x, y, callback):
    global _transition_popover, _transition_menu, _transition_audio_mute_menu, _transition_softness_menu

    if _transition_menu == None:
        _transition_menu = guipopover.menu_clear_or_create(_transition_menu)

        clip_section = Gio.Menu.new()
        add_menu_action(clip_section, _("Rerender"), "transitionclipmenu.rerender", ("re_render", None), callback)
        add_menu_action(clip_section, _("Edit Filters"), "transitionclipmenu.openineditor", ("open_in_editor", None), callback)
        _transition_menu.append_section(None, clip_section)

        mute_section = Gio.Menu.new()
        _transition_audio_mute_menu = Gio.Menu.new()
        _fill_audio_mute_menu(_transition_audio_mute_menu, clip, callback, "transitionclipmenu.")
        mute_section.append_submenu(_("Mute"), _transition_audio_mute_menu)
        _transition_menu.append_section(None, mute_section)

        _transition_softness_menu = Gio.Menu.new()
        _fill_softness_menu(_transition_softness_menu, clip, callback)
        _transition_menu.append_section(None, _transition_softness_menu)
        
        filters_section = Gio.Menu.new()
        add_filter_menu = Gio.Menu.new()
        _fill_filters_menus(add_filter_menu, callback, "add_filter", "transitionclipmenu.addfilter.")
        filters_section.append_submenu(_("Add Filter"), add_filter_menu)
        clone_sub_menu = Gio.Menu.new()
        _fill_clone_filters_menu(clone_sub_menu, callback, False, False, True)
        filters_section.append_submenu(_("Clone Filter"), clone_sub_menu)
        add_menu_action(filters_section, _("Clear Filters"), "transitionclipmenu.clearfilters",  ("clear_filters", None), callback, True, None, "clear_filters")
        add_menu_action(filters_section, _("Paste Filters"), "transitionclipmenu.pastefilters",  ("paste_filters", None), callback, True, None, "pastefiltersaction")
        _transition_menu.append_section(None, filters_section)

    else: # Menu items with possible state changes need to recreated.
        guipopover.menu_clear_or_create(_transition_audio_mute_menu)
        _fill_audio_mute_menu(_transition_audio_mute_menu, clip, callback, "transitionclipmenu.")
        guipopover.menu_clear_or_create(_transition_softness_menu)
        _fill_softness_menu(_transition_softness_menu, clip, callback)

    rect = guipopover.create_rect(x, y)
    _transition_popover = guipopover.new_mouse_popover(widget, _transition_menu, rect, Gtk.PositionType.TOP)

def _fill_softness_menu(softness_menu, clip, callback):
    active = (clip.rendered_type == appconsts.RENDERED_WIPE)
    add_menu_action(softness_menu, _("Set Wipe Softness"), "transitionclipmenu.softness", ("set_softness", False), callback, active, None) 
    add_menu_action(softness_menu, _("Set Transition Length"), "transitionclipmenu.length", ("set_transition_length", False), callback, True, None) 
    
def _fill_clip_monitor_section(clip_monitor_section, clip, track, callback):
    active = True
    if hasattr(clip, "create_data"):
        if str(type(clip.create_data)) == "<class 'patternproducer.BinColorClip'>":
            active = False
        
    add_menu_action(clip_monitor_section, _("Open in Clip Monitor"), "clipmenu.openinmonitor", ("open_in_clip_monitor", None), callback, active)

def _fill_audio_clip_monitor_section(clip_monitor_section, clip, track, callback):
    active = True
    if hasattr(clip, "create_data"):
        if str(type(clip.create_data)) == "<class 'patternproducer.BinColorClip'>":
            active = False
    
    add_menu_action(clip_monitor_section, _("Open in Clip Monitor"), "audioclipmenu.openinmonitor", ("open_in_clip_monitor", None), callback, active)

def _fill_multi_audio_section(multi_audio_section, clip, track, callback):
    active = (track.type == appconsts.VIDEO)
    if clip.media_type == appconsts.IMAGE_SEQUENCE or clip.media_type == appconsts.IMAGE or clip.media_type == appconsts.PATTERN_PRODUCER:
        active = False
    add_menu_action(multi_audio_section, _("Split Audio"), "multiclipmenu.multisplitaudio",  ("multi_split_audio", None), callback, active)
    active = True
    if clip.media_type == appconsts.IMAGE_SEQUENCE or clip.media_type == appconsts.IMAGE or clip.media_type == appconsts.PATTERN_PRODUCER:
        active = False
    add_menu_action(multi_audio_section, _("Split Audio Synched"), "multiclipmenu.multisplitaudiosynched",  ("multi_split_audio_synched", None), callback, active, None, "split_selected")
    if clip.media_type == appconsts.IMAGE_SEQUENCE or clip.media_type == appconsts.IMAGE or clip.media_type == appconsts.PATTERN_PRODUCER:
        active = False

    add_menu_action(multi_audio_section, _("Mute Audio"), "multiclipmenu.muteaudio",  ("multi_mute_audio", None), callback, active, None, "toggle_audio_mute")
    add_menu_action(multi_audio_section, _("Unmute Audio"), "multiclipmenu.unmuteaudio",  ("multi_unmute_audio", None), callback, active, None, "toggle_audio_mute")

def _fill_multi_sync_section(sync_section, clip, track, callback):
    add_menu_action(sync_section,_("Select Sync Parent Clip..."), "clipmenu.multisetmaster",  ("multi_set_master", None), callback, True, None, "set_sync_relation")
    add_menu_action(sync_section,_("Resync"), "clipmenu.multiresync", ("multi_resync", None), callback, True, None, "resync_selected")
    add_menu_action(sync_section,_("Clear Sync Relations"), "clipmenu.multiclearsyncrel",  ("multi_clear_sync_rel", None), callback, True, None, "clear_sync_relation")

def _fill_audio_menu(audio_submenu, clip, track, callback):
    if track.type == appconsts.VIDEO:
        active = True
        if clip.media_type == appconsts.IMAGE_SEQUENCE or clip.media_type == appconsts.IMAGE or clip.media_type == appconsts.PATTERN_PRODUCER:
            active = False
        add_menu_action(audio_submenu, _("Split Audio"), "clipmenu.splitaudio",  ("split_audio", None), callback, active)

        active = True
        if clip.media_type == appconsts.IMAGE_SEQUENCE or clip.media_type == appconsts.IMAGE or clip.media_type == appconsts.PATTERN_PRODUCER:
            active = False
        add_menu_action(audio_submenu, _("Split Audio Synched"), "clipmenu.splitaudiosynched", ("split_audio_synched", None), callback, active, None, "split_selected")

    active = True
    if utils.is_mlt_xml_file(clip.path) == True:
        active = False
    if clip.media_type == appconsts.IMAGE_SEQUENCE or clip.media_type == appconsts.IMAGE or clip.media_type == appconsts.PATTERN_PRODUCER:
        active = False

    info = utils.get_file_producer_info(clip)
    channels = int(info["channels"])
    if channels == 0:
        active = False
    active = True
    add_menu_action(audio_submenu, _("Select Clip to Audio Sync With..."), "clipmenu.setaudiosyncclip", ("set_audio_sync_clip", None), callback, active)
        
    active = not(clip.mute_filter==None)
    add_menu_action(audio_submenu, _("Unmute"), "clipmenu.unmuteclip", ("mute_clip", False), callback, active, None, "toggle_audio_mute")

    active = (clip.mute_filter==None)
    add_menu_action(audio_submenu, _("Mute Audio"), "clipmenu.muteclip", ("mute_clip", True), callback, active, None, "toggle_audio_mute")

def _get_properties_submenu(callback, is_audio_properties=False):
    if is_audio_properties == True:
        pre_id = "audio"
    else:
        pre_id = ""

    properties_submenu = Gio.Menu.new()

    add_menu_action(properties_submenu, _("Rename Clip"), pre_id + "clipmenu.rename", ("rename_clip", None), callback)
    
    color_submenu = Gio.Menu.new()
    add_menu_action(color_submenu, _("Default"), pre_id + "clipmenu.colordefault", ("clip_color", "default"), callback)
    add_menu_action(color_submenu, _("Red"), pre_id + "clipmenu.colorred", ("clip_color", "red"), callback)
    add_menu_action(color_submenu, _("Green"), pre_id + "clipmenu.colorgreen", ("clip_color", "green"), callback)
    add_menu_action(color_submenu, _("Blue"), pre_id + "clipmenu.colorblue", ("clip_color", "blue"), callback)
    add_menu_action(color_submenu, _("Orange"), pre_id + "clipmenu.colororange", ("clip_color", "orange"), callback)
    add_menu_action(color_submenu, _("Brown"), pre_id + "clipmenu.colorbrown",  ("clip_color", "brown"), callback)
    add_menu_action(color_submenu, _("Olive"), pre_id + "clipmenu.colorolive",  ("clip_color", "olive"), callback)
    properties_submenu.append_submenu(_("Clip Color"), color_submenu)

    return properties_submenu

def _fill_markers_menu(markers_submenu, markers_submenu_static_items, clip, callback, is_audio_markers=False):
    if is_audio_markers == True:
        pre_id = "audio"
    else:
        pre_id = ""
        
    markers_exist = len(clip.markers) != 0
    if markers_exist:
        for i in range(0, len(clip.markers)):
            marker = clip.markers[i]
            name, frame = marker
            item_str = utils.get_tc_string(frame) + " " + name
            add_menu_action(markers_submenu, item_str, pre_id + "clipmenu.markeritems." + str(i),  ("go_to_clip_marker", str(i)), callback)
    else:
            add_menu_action(markers_submenu, _("No Clip Markers"), pre_id + "clipmenu.markeritems.nomarkers",  (None, None), callback, False)

    add_menu_action(markers_submenu_static_items, _("Add Clip Marker At Playhead Position"), pre_id + "clipmenu.markeritems.addclipmarker",  ("add_clip_marker", None), callback)
    add_menu_action(markers_submenu_static_items, _("Delete Clip Marker At Playhead Position"), pre_id + "clipmenu.markeritems.deleteclipmarker",  ("delete_clip_marker", None), callback)
    add_menu_action(markers_submenu_static_items, _("Rename Clip Marker At Playhead Position"), pre_id + "clipmenu.markeritems.renameclipmarker",  ("rename_clip_marker", None), callback)
    add_menu_action(markers_submenu_static_items, _("Delete All Clip Markers"), pre_id + "clipmenu.markeritems.deleteall",  ("deleteall_clip_markers", None), callback)

def _fill_reload_section(reload_section, clip, callback):
    if clip.media_type != appconsts.PATTERN_PRODUCER and clip.container_data == None:
        add_menu_action(reload_section, _("Reload Media From Disk"), "clipmenu.reload",  ("reload_media", None), callback)
    else:
        add_menu_action(reload_section, _("Reload Media From Disk"), "clipmenu.reload",  ("reload_media", None), callback, False)

def _fill_edit_actions_menu(edit_actions_menu, clip, track, callback):
    kf_section = Gio.Menu.new()
    if (clip.media_type == appconsts.IMAGE_SEQUENCE or clip.media_type == appconsts.IMAGE or clip.media_type == appconsts.PATTERN_PRODUCER) == False:
        add_menu_action(edit_actions_menu, _("Volume Keyframes"), "clipmenu.volumekfs",  ("volumekf", None), callback)
    if track.type == appconsts.VIDEO:
        add_menu_action(edit_actions_menu,_("Brightness Keyframes"), "clipmenu.brightkfs",  ("brightnesskf", None), callback)
    edit_actions_menu.append_section(None, kf_section)

    del_section = Gio.Menu.new()
    add_menu_action(del_section,_("Delete"), "clipmenu.delete",  ("delete", None), callback,  True, None, None, _("Delete"))
    add_menu_action(del_section,_("Lift"), "clipmenu.lift",  ("lift", None), callback, True, None, "lift")
    add_menu_action(del_section, _("Ripple Delete Clip Range"), "clipmenu.ripplerange",  ("ripplerange", None), callback)
    edit_actions_menu.append_section(None, del_section)

    sync_section = Gio.Menu.new()

    active = (clip.sync_data != None)
    add_menu_action(sync_section,_("Resync"), "clipmenu.resync",  ("resync", None), callback, active, None, "resync_selected")
    add_menu_action(sync_section,_("Clear Sync Relation"), "clipmenu.clearsyncrel",  ("clear_sync_rel", None), callback, active, None, "clear_sync_relation")

    active = (clip.sync_data == None)
    add_menu_action(sync_section,_("Select Sync Parent Clip..."), "clipmenu.setmaster",  ("set_master", None), callback, active, None, "set_sync_relation")
    edit_actions_menu.append_section(None, sync_section)

    length_section = Gio.Menu.new()
    add_menu_action(length_section, _("Set Clip Length..."), "clipmenu.length",  ("length", None), callback, True, None, "set_length")
    add_menu_action(length_section, _("Stretch Over Next Blank"), "clipmenu.stretchnext",  ("stretch_next", None), callback)
    add_menu_action(length_section,_("Stretch Over Prev Blank"), "clipmenu.stretchprev",  ("stretch_prev", None), callback)
    edit_actions_menu.append_section(None, length_section)

def _fill_tool_integration_menu(tools_sub_menu, clip, callback):

    action_section = Gio.Menu.new()
    if clip.slowmo_data != None:
        slowmo_type, orig_file_path, slowmo_clip_media_area, speed, orig_media_in, orig_media_out = clip.slowmo_data
    else:
        slowmo_type = None
    active = ((slowmo_type == None) or (slowmo_type == appconsts.SLOWMO_SLOW_FAST))
    add_menu_action(action_section,_("Slow/Fast"), "clipslowmo.slowfast",  ("slowfast", clip), callback, active)
    active = ((slowmo_type == None) or (slowmo_type == appconsts.SLOWMO_REVERSE))
    add_menu_action(action_section,_("Reverse"), "clipslowmo.reverse",  ("reverse", clip), callback, active)
    tools_sub_menu.append_section(None, action_section)
    
    revert_section = Gio.Menu.new()
    active = (clip.slowmo_data != None)
    add_menu_action(revert_section,_("Revert To Original Media"), "clipslowmo.revert",  ("revert", clip), callback, active)
    tools_sub_menu.append_section(None, revert_section)
    
def _fill_select_menu(select_menu, callback, is_audio_select=False):
    if is_audio_select == True:
        pre_id = "audio"
    else:
        pre_id = ""
    select_section = Gio.Menu.new()
    add_menu_action(select_section, _("All Clips After"), pre_id + "clipmenu.selectallafter",  ("select_all_after", None), callback)
    add_menu_action(select_section, _("All Clips Before"), pre_id + "clipmenu.selectallbefore",  ("select_all_before", None), callback)
    select_menu.append_section(None, select_section)

    mark_section = Gio.Menu.new()
    add_menu_action(mark_section, _("Mark Clip Range"), pre_id + "clipmenu.markcliprange",  ("mark_clip_range", None), callback)
    select_menu.append_section(None, mark_section)

def _fill_filters_menus(sub_menu, callback, item_id, action_id):
    j = 0
    for group in mltfilters.groups:
        group_name, filters_array = group
        
        group_menu = Gio.Menu.new()
        sub_menu.append_submenu(group_name, group_menu)
        i = 0
        for filter_info in filters_array:
            add_menu_action(group_menu, translations.get_filter_name(filter_info.name), action_id + str(j) + "." + str(i), (item_id, filter_info), callback)
            i += 1
        j += 1

def _fill_clone_filters_menu(clone_sub_menu, callback, is_multi=False, is_audio=False, is_transition=False):
    if is_audio == True:
        preid = "audio"
    elif is_multi == True:
        preid = "multi"
    elif is_transition == True:
        preid = "transition"
    else:
        preid = ""

    add_menu_action(clone_sub_menu, _("From Next Clip"), preid + "clipmenu.clonefromnext", ("clone_filters_from_next", is_multi), callback)
    add_menu_action(clone_sub_menu, _("From Previous Clip"), preid + "clipmenu.clonefromprev", ("clone_filters_from_prev", is_multi), callback)

def _fill_compositors_section(compositor_section, clip, track, callback):
    if track.id <= current_sequence().first_video_index or current_sequence().compositing_mode == appconsts.COMPOSITING_MODE_STANDARD_FULL_TRACK:
        active = False
    else:
        active = True
    add_menu_action(compositor_section, _("Add Compositor..."), "clipmenu.addcompositor",  ("add_compositor", None), callback, active)
    
    if len(current_sequence().get_clip_compositors(clip)) == 0 or current_sequence().compositing_mode == appconsts.COMPOSITING_MODE_STANDARD_FULL_TRACK:
        active = False
    else:
        active = True
    add_menu_action(compositor_section, _("Delete Compositor"), "clipmenu.deletecompositors",  ("delete_compositors", None), callback, active)

def _fill_title_section(title_section, clip, callback):
    active = (clip.titler_data != None)
    add_menu_action(title_section, _("Edit Title"), "clipmenu.edittitle",  ("edit_title", None), callback, active)

def _fill_generator_section(generator_section, clip, callback):
        
    active = (clip.container_data != None)
    genactive = active
    if clip.container_data != None and clip.container_data.container_type != appconsts.CONTAINER_CLIP_FLUXITY:
        genactive = False
    seq_link_active = False 
    if clip.container_data != None and clip.container_data.container_type == appconsts.CONTAINER_CLIP_SEQUENCE_LINK:
        seq_link_active = True

    add_menu_action(generator_section, _("Edit Generator Properties..."), "clipmenu.ccedit",  ("cc_edit_program", None), callback, genactive)
    add_menu_action(generator_section, _("Create Cloned Generator..."), "clipmenu.ccclonegen",  ("cc_clone_generator", None), callback, genactive)
    add_menu_action(generator_section, _("Update Sequence Link Clip"), "clipmenu.updateseqlink", ("cc_update_seq_link", None),  callback, seq_link_active)

    generator_section.append_submenu(_("Generator and Container Rendering"), _generator_sub_menu)
        
def _fill_generator_render_section(generator_section, clip, callback):
    active = (clip.container_data != None)
    
    add_menu_action(generator_section, _("Render Clip..."), "clipmenu.ccrender",  ("cc_render_clip", None), callback, active)
    add_menu_action(generator_section, _("Render Settings..."), "clipmenu.ccencoding",  ("cc_render_settings", None), callback, active)
    add_menu_action(generator_section, _("Switch to Unrendered Media"), "clipmenu.ccgotounrendered", ("cc_go_to_underdered", None),  callback, active)
    add_menu_action(generator_section, _("Set Default Encoding..."), "clipmenu.ccdefaultencoding", ("cc_default_encoding", None),  callback, active)
    
def _fill_audio_clip_sync_section(sync_section, clip, callback):
    is_synched = (clip.sync_data != None)
    add_menu_action(sync_section, _("Resync"), "audioclipmenu.resync", ("resync", None), callback, is_synched, None, "resync_selected")
    add_menu_action(sync_section, _("Clear Sync Relation"), "audioclipmenu.clearsyncrel", ("clear_sync_rel", None), callback, is_synched, None, "clear_sync_relation")
    add_menu_action(sync_section, _("Select Sync Parent Clip..."), "audioclipmenu.setmaster", ("set_master", None), callback, (not is_synched), None, "set_sync_relation")

def _fill_audio_mute_menu(audio_mute_menu, clip, callback, preid=""):
    active = not(clip.mute_filter==None)
    add_menu_action(audio_mute_menu, _("Unmute"), preid + "audioclipmenu.unmuteclip", ("mute_clip", False), callback, active, None, "toggle_audio_mute") 

    active = (clip.mute_filter==None)
    add_menu_action(audio_mute_menu, _("Mute Audio"), preid + "audioclipmenu.muteclip", ("mute_clip", True), callback, active, None, "toggle_audio_mute")

def _fill_audio_edit_actions_menu(edit_actions_menu, callback):
    kf_section = Gio.Menu.new()
    add_menu_action(edit_actions_menu, _("Volume Keyframes"), "audioclipmenu.volumekfs",  ("volumekf", None), callback)
    edit_actions_menu.append_section(None, kf_section)

    del_section = Gio.Menu.new()
    add_menu_action(del_section,_("Delete"), "audioclipmenu.delete",  ("delete", None), callback)
    add_menu_action(del_section,_("Lift"), "audioclipmenu.delete",  ("lift", None), callback)
    add_menu_action(del_section, _("Ripple Delete Clip Range"), "audioclipmenu.ripplerange",  ("ripplerange", None), callback)
    edit_actions_menu.append_section(None, del_section)

    length_section = Gio.Menu.new()
    add_menu_action(length_section, _("Set Clip Length..."), "audioclipmenu.length",  ("length", None), callback, True, None, "set_length")
    add_menu_action(length_section, _("Stretch Over Next Blank"), "audioclipmenu.stretchnext",  ("stretch_next", None), callback)
    add_menu_action(length_section,_("Stretch Over Prev Blank"), "audioclipmenu.stretchprev",  ("stretch_prev", None), callback)
    edit_actions_menu.append_section(None, length_section)

def _fill_audio_filters_add_menu_item(audio_filters_menu, callback):
    audio_groups = mltfilters.get_audio_filters_groups()
    j = 0
    for group in audio_groups:
        if group == None:
            continue
        group_name, filters_array = group
        
        group_menu = Gio.Menu.new()
        audio_filters_menu.append_submenu(group_name, group_menu)
        i = 0
        for filter_info in filters_array:
            add_menu_action(group_menu, translations.get_filter_name(filter_info.name), "audioclipmenu.addfilter." + str(j) + "." + str(i), ("add_filter", filter_info), callback)
            i += 1
        j += 1

# ------------------------------------------------------ kf tool menus
def kftool_popover_menu_show(widget, kftool, x, y, callback, callback_snapping):
    global _kftool_popover, _kftool_menu, _leading_submenu, _trailing_submenu, \
    _params_submenu, _snapping_submenu

    if _kftool_menu == None:
        _kftool_menu = guipopover.menu_clear_or_create(_kftool_menu)

        params_section = Gio.Menu.new()
        _params_submenu = Gio.Menu.new()
        _fill_params_submenu(_params_submenu, kftool, callback)
        params_section.append_submenu(_("Select Edit Filter"), _params_submenu)
        _kftool_menu.append_section(None, params_section)

        leadtrail_section = Gio.Menu.new()
        _leading_submenu = Gio.Menu.new()
        _fill_leading_menu(_leading_submenu, kftool, callback)
        leadtrail_section.append_submenu(_("Leading Keyframes"), _leading_submenu)
        _trailing_submenu = Gio.Menu.new()
        _fill_trailing_menu(_trailing_submenu, kftool, callback)
        leadtrail_section.append_submenu(_("Trailing Keyframes"), _trailing_submenu)
        _kftool_menu.append_section(None, leadtrail_section)

        snapping_section = Gio.Menu.new()
        _snapping_submenu = Gio.Menu.new()
        _fill_snapping_submenu(_snapping_submenu, kftool, callback_snapping)
        snapping_section.append_submenu(_("Value Snapping"), _snapping_submenu)
        _kftool_menu.append_section(None, snapping_section)

        plyhead_section = Gio.Menu.new()
        guipopover.add_menu_action_check(plyhead_section, _("Playhead Follows Dragged Keyframe"), "kftoolmenu.playheadfollows", kftool.get_playback_follows, ("playhead_follows", None), callback)
        _kftool_menu.append_section(None, plyhead_section)

        exit_section = Gio.Menu.new()
        add_menu_action(exit_section, _("Open in Edit Panel Keyframe Editor"), "kftoolmenu.editpanel",  ("editpanel", None), callback)
        add_menu_action(exit_section, _("Exit Edit"), "kftoolmenu.exit",  ("exit", None), callback)
        _kftool_menu.append_section(None, exit_section)

    else:
        guipopover.menu_clear_or_create(_params_submenu)
        _fill_params_submenu(_params_submenu, kftool, callback)
        
        guipopover.menu_clear_or_create(_leading_submenu)
        _fill_leading_menu(_leading_submenu, kftool, callback)
        
        guipopover.menu_clear_or_create(_trailing_submenu)
        _fill_trailing_menu(_trailing_submenu, kftool, callback)

        guipopover.menu_clear_or_create(_snapping_submenu)
        _fill_snapping_submenu(_snapping_submenu, kftool, callback_snapping)

    rect = guipopover.create_rect(x, y)
    _kftool_popover = guipopover.new_mouse_popover(widget, _kftool_menu, rect, Gtk.PositionType.TOP)
    
def _fill_leading_menu(leading_submenu, kftool, callback):
    active = False
    before_kfs = len(kftool.get_out_of_range_before_kfs())
    if before_kfs > 1:
        active = True
    add_menu_action(leading_submenu, _("Delete all but first Keyframe before Clip Range"), "kftoolmenu.deleteallbefore",  ("delete_all_before", None), callback, active)

    active = False
    if len(kftool.keyframes) > 1 and before_kfs > 0:
        active = True 
    add_menu_action(leading_submenu, _("Set Keyframe at Frame 0 to value of next Keyframe"), "kftoolmenu.zeronext",  ("zero_next", None), callback, active)

def _fill_trailing_menu(trailing_submenu, kftool, callback):
    active = False
    after_kfs = len(kftool.get_out_of_range_after_kfs())
    if after_kfs > 0 and kftool.edit_type == VOLUME_KF_EDIT:
        active = True
    add_menu_action(trailing_submenu, _("Delete all but last Keyframe after Clip Range"), "kftoolmenu.deleteallbutlastafter",  ("delete_all_but_last_after", None), callback, active)

    active = False
    if after_kfs > 0 and kftool.edit_type != VOLUME_KF_EDIT:
        active = True
    add_menu_action(trailing_submenu, _("Delete all Keyframe after Clip Range"), "kftoolmenu.deleteallafter",  ("delete_all_after", None), callback, active)

def _fill_params_submenu(params_submenu, kftool, callback):
    kftool_params = kftool.get_clip_kftool_editable_params_data()
    if len(kftool_params) > 0:
        param_index = 0
        for param_data in kftool_params:
            p_name, filt, i, disp_name = param_data 

            item_text = filt.info.name  + ": " +  disp_name
            add_menu_action(params_submenu, item_text, "kftoolmenu.editparam." + str(param_index),  ("edit_param", param_index), callback)
            param_index += 1
    else:
        add_menu_action(params_submenu, _("No additional Keyframe Tool editable Params"), "kftoolmenu.noparams",  (None, None), callback, False)

def _fill_snapping_submenu(snapping_submenu, kftool, callback_snapping):
    snapping = kftool.get_snapping_value()

    items_data = [("1", "1"), ( "3", "3"), ("5", "5")]
    active_index = 0
    if snapping == 3:
        active_index = 1
    if snapping == 5:
        active_index = 2
        
    guipopover.add_menu_action_all_items_radio(snapping_submenu, items_data, "kftoolmenu.snappin", active_index, callback_snapping)



# --------------------------------------------------------------- keyframe type
def kftype_select_popover_menu_show(widget, kf_type, x, y, callback):

    #if _kf_select_menu == None:
    global _kf_select_popover, _kf_select_menu
    
    _kf_select_menu = guipopover.menu_clear_or_create(_kf_select_menu)
    """
    items_data = [( _("Linear"), "linear"), ( _("Smooth"), "smooth"), ( _("Discrete"), "discrete")]
    if kf_type == appconsts.KEYFRAME_LINEAR:
        active_index = 0
    elif  kf_type == appconsts.KEYFRAME_SMOOTH:
        active_index = 1
    else:
        active_index = 2

    kftype_section = Gio.Menu.new()    
    guipopover.add_menu_action_all_items_radio(kftype_section, items_data, "kftoolkftypemenu.selecttype", active_index, callback)
    _kf_select_menu.append_section(None, kftype_section)
    """
    
    text_smooth = ""
    text_effect = ""
    if kf_type == appconsts.KEYFRAME_LINEAR:
        active_index = 0
    elif kf_type == appconsts.KEYFRAME_SMOOTH:
        active_index = 1
    elif kf_type == appconsts.KEYFRAME_DISCRETE:
        active_index = 2
    elif kf_type in animatedvalue.SMOOTH_EXTENDED_KEYFRAME_TYPES:
        active_index = 3
        text_smooth = animatedvalue.TYPE_TO_NAME[kf_type] +  " - "
    else:
        active_index = 4
        text_effect = animatedvalue.TYPE_TO_NAME[kf_type] +  " - "

    items_data = [( _("Linear"), str(appconsts.KEYFRAME_LINEAR)), 
                  ( _("Smooth"), str(appconsts.KEYFRAME_SMOOTH)), 
                  ( _("Discrete"), str(appconsts.KEYFRAME_DISCRETE)), 
                  ( text_smooth + _("Smooth Extended") + "...", "smoothkfs"),
                  ( text_effect + _("Effect") + "...", "effectkfs")]
                  
    kftype_section = Gio.Menu.new()   
    guipopover.add_menu_action_all_items_radio(kftype_section, items_data, "kftoolkftypemenu.selecttype", active_index, callback)
    _kf_select_menu.append_section(None, kftype_section)

    kfcopy_section = Gio.Menu.new()
    add_menu_action(kfcopy_section,_("Copy Keyframe Value"), "kftoolkftypemenu.copykf",  ("copykf", None), callback)
    add_menu_action(kfcopy_section,_("Paste Keyframe Value"), "kftoolkftypemenu.pastekf",  ("pastekf", None), callback)
    add_menu_action(kfcopy_section,_("Copy Keyframe Value From Next"), "kftoolkftypemenu.clonenextkf",  ("clonekfnext", None), callback)
    add_menu_action(kfcopy_section,_("Copy Keyframe Value From Previous"), "kftoolkftypemenu.cloneprevkf",  ("clonekfprev", None), callback)
    _kf_select_menu.append_section(None, kfcopy_section)

    rect = guipopover.create_rect(x, y)
    _kf_select_popover = guipopover.new_mouse_popover(widget, _kf_select_menu, rect, Gtk.PositionType.TOP)
    
