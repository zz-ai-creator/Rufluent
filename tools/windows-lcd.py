"""Prepare an optional local Cargo patch. Never edit Cargo's registry."""
import argparse
import hashlib
import os
from pathlib import Path
import tarfile
import subprocess

name = "i-slint-renderer-skia-1.19.1"
digest = "8cfe63a57dc99c4a502b5cd805458380a98bcd30c80b21260d40597026fea11b"
cargo_home = Path(os.environ.get("CARGO_HOME", Path.home()/".cargo")).resolve()
cache = cargo_home/"registry/cache"
out = Path(__file__).resolve().parents[1]/".local/windows-lcd"
out.mkdir(parents=True, exist_ok=True)


def replace(source, old, new):
    if source.count(old) != 1:
        raise ValueError(f"Unexpected source for {old}")
    return source.replace(old, new)


def save(path, data):
    if not path.is_file() or path.read_bytes() != data:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)


def verified_archive(name, digest):
    def find():
        paths = list(cache.glob(f"*/{name}.crate"))
        for archive in paths:
            if hashlib.sha256(archive.read_bytes()).hexdigest() == digest:
                return archive
        if paths:
            raise SystemExit(f"Checksum mismatch for {name}. Check the Cargo registry cache.")

    archive = find()
    if archive:
        return archive
    # The patched manifest cannot resolve its path dependencies until these
    # three sources exist. Ask Cargo for the exact release, honoring offline mode.
    crate, version = name.rsplit("-", 1)
    command = ["cargo", "info", "--registry", "crates-io", f"{crate}@{version}"]
    env = dict(os.environ, CARGO_HOME=str(cargo_home))
    if subprocess.run(command, cwd=out, env=env, stdout=subprocess.DEVNULL).returncode:
        raise SystemExit(f"Cannot fetch {name}. Check Cargo network settings and retry.")
    archive = find()
    if not archive:
        raise SystemExit(f"Missing {name} after Cargo download. Check CARGO_HOME.")
    return archive


def entries(name, digest):
    archive = verified_archive(name, digest)
    with tarfile.open(archive) as package:
        for entry in package:
            if not entry.isfile():
                continue
            target = (out/entry.name).resolve()
            if not target.is_relative_to(out/name):
                raise ValueError(entry.name)
            data = package.extractfile(entry).read()
            yield entry, target, data


parser = argparse.ArgumentParser()
parser.add_argument("--uia-only", action="store_true", help="Prepare only the Windows accessibility backend")
parser.add_argument("--toolbar-trace",action="store_true",help="Measure private toolbar software presentations")
parser.add_argument("--tab-trace",action="store_true",help="Instrument only the private tab animation verification build")
args=parser.parse_args()
if not args.uia_only:
    for entry, target, data in entries(name, digest):
        if entry.name == name+"/itemrenderer.rs":
            data = replace(data.decode(), "font.set_subpixel(true);", """font.set_subpixel(true);
        // Rufluent: use LCD only on the opted-in opaque RGB target.
        if self.lcd_target() {
            font.set_edging(skia_safe::font::Edging::SubpixelAntiAlias);
        }""").encode()
            source = replace(data.decode(), "fn save_canvas_and_pixel_align_origin(&self, anchor: PhysicalPoint)", """fn lcd_target(&self) -> bool {
        cfg!(target_os = "windows")
            && self.surface.map_or_else(
                || std::env::var("RUFLUENT_SNAPSHOT_TEXT").as_deref() == Ok("rgb"),
                |s| s.name() == "software")
            && self.canvas.props().is_some_and(|p| p.pixel_geometry() == skia_safe::PixelGeometry::RGBH)
    }

    fn fractional_text_origin(&self) -> bool {
        static FRACTIONAL: std::sync::OnceLock<bool> = std::sync::OnceLock::new();
        static WINDOW_FRACTIONAL: std::sync::OnceLock<bool> = std::sync::OnceLock::new();
        self.lcd_target() || self.surface.map_or_else(
            || *FRACTIONAL.get_or_init(|| std::env::var("RUFLUENT_SNAPSHOT_TEXT").as_deref() == Ok("fractional")),
            |surface| surface.name() == "software" && *WINDOW_FRACTIONAL.get_or_init(||
                std::env::var("RUFLUENT_LCD").as_deref() == Ok("fractional"))
        )
    }

    fn save_canvas_and_pixel_align_origin(&self, anchor: PhysicalPoint, fractional_x: bool)""")
            source = replace(source, "let mut target_point = local_to_device.map_point(to_skia_point(anchor));\n\n        target_point.x = target_point.x.round();",
                """let mut target_point = local_to_device.map_point(to_skia_point(anchor));
        if !fractional_x { target_point.x = target_point.x.round(); }""")
            for kind, flag in [("draw_text", "self.fractional_text_origin()"), ("draw_text_input", "false")]:
                source = replace(source, f"pixel_align_origin(anchor);\n        sharedparley::{kind}(",
                                 f"pixel_align_origin(anchor, {flag});\n        sharedparley::{kind}(")
            data = source.encode()
        if entry.name == name+"/lib.rs":
            source = replace(data.decode(), "        let mut target = skia_safe::surfaces::raster(", """        // Explicit RGB snapshots only for a known opaque Windows background.
        // Leave the compositor and transparent export path unchanged.
        let rgb_snapshot = cfg!(target_os = "windows")
            && std::env::var("RUFLUENT_SNAPSHOT_TEXT").as_deref() == Ok("rgb")
            && WindowInner::from_pub(window).window_item_rc().is_some_and(|item| {
                item.downcast::<i_slint_core::items::WindowItem>()
                    .is_some_and(|w| w.as_pin_ref().background().is_opaque())
            });
        let props = rgb_snapshot.then(|| skia_safe::SurfaceProps::new(
            skia_safe::SurfacePropsFlags::DEFAULT, skia_safe::PixelGeometry::RGBH
        ));
        let mut target = skia_safe::surfaces::raster(""")
            source = replace(source, """        let mut target = skia_safe::surfaces::raster(
            &image_info(
                (size.width as i32, size.height as i32),
                skia_safe::ColorType::RGBA8888,""", """        let mut target = skia_safe::surfaces::raster(
            &image_info(
                (size.width as i32, size.height as i32),
                if rgb_snapshot { skia_safe::ColorType::BGRA8888 } else { skia_safe::ColorType::RGBA8888 },""")
            source = replace(source, "target.image_info().with_alpha_type(skia_safe::AlphaType::Unpremul)",
                "target.image_info().with_color_type(skia_safe::ColorType::RGBA8888).with_alpha_type(skia_safe::AlphaType::Unpremul)")
            data = replace(source, """                skia_safe::AlphaType::Premul,
            ),
            None,
            None,
        )
        .ok_or_else(|| "Error creating a Skia surface for the snapshot""", """                if rgb_snapshot { skia_safe::AlphaType::Opaque } else { skia_safe::AlphaType::Premul },
            ),
            None,
            props.as_ref(),
        )
        .ok_or_else(|| "Error creating a Skia surface for the snapshot""").encode()
        if entry.name == name+"/software_surface.rs":
            source = replace(data.decode(), "let mut surface_borrow =", """// Rufluent: do not infer panel order from OS or DPI.
                static RGB: std::sync::OnceLock<bool> = std::sync::OnceLock::new();
                let props = (cfg!(target_os = "windows") && *RGB.get_or_init(||
                    std::env::var("RUFLUENT_LCD").as_deref() == Ok("rgb")
                )).then(|| skia_safe::SurfaceProps::new(
                    skia_safe::SurfacePropsFlags::DEFAULT, skia_safe::PixelGeometry::RGBH
                ));
                let mut surface_borrow =""")
            data = replace(source,"pixels, row_bytes, None)", "pixels, row_bytes, props.as_ref())").encode()
            if args.toolbar_trace:
                hook = (Path(__file__).parent.parent/"verify/toolbar-frame.rs.in").read_text(encoding="utf8")
                marker = "        if let Some(dirty_region) = dirty_region {"
                data = replace(data.decode(),marker,hook+"\n"+marker).encode()
            if args.tab_trace:
                hook = (Path(__file__).parent.parent/"verify/tab-frame.rs.in").read_text(encoding="utf8")
                marker = "        if let Some(dirty_region) = dirty_region {"
                data = replace(data.decode(),marker,hook+"\n"+marker).encode()
        save(target, data)
    print(out/name)

name = "i-slint-backend-winit-1.19.1"
digest = "2d170c0918bd38f3afd3dcced2056f8741b8652867ab2554d58a47ad870eab09"
for entry, target, data in entries(name, digest):
    if entry.name == name+"/winitwindowadapter.rs":
        source = replace(data.decode(), "        Ok(attrs)", """        #[cfg(target_os = "windows")]
        if std::env::var_os("RUFLUENT_BACKGROUND_TEST").as_deref() == Some(std::ffi::OsStr::new("1")) {
            use winit::platform::windows::WindowAttributesExtWindows;
            attrs = attrs.with_active(false)
                .with_window_level(winit::window::WindowLevel::AlwaysOnBottom)
                .with_skip_taskbar(true);
        }
        Ok(attrs)""")
        source = replace(source, "    let hwnd = HWND(handle.hwnd.get() as *mut _);",
            """    let hwnd = HWND(handle.hwnd.get() as *mut _);
    if std::env::var_os("RUFLUENT_BACKGROUND_TEST").as_deref() == Some(std::ffi::OsStr::new("1")) {
        use windows::Win32::UI::WindowsAndMessaging::*;
        // Only the verification window, before its first ShowWindow.
        unsafe {
            let style = GetWindowLongW(hwnd, GWL_EXSTYLE);
            SetWindowLongW(hwnd, GWL_EXSTYLE, style | WS_EX_NOACTIVATE.0 as i32);
        }
    }""")
        data = replace(source, "        let adapter = adapter as *mut Weak<WinitWindowAdapter>;", """        let adapter = adapter as *mut Weak<WinitWindowAdapter>;
        if msg == windows::Win32::UI::WindowsAndMessaging::WM_STYLECHANGING
            && wparam.0 as i32 == windows::Win32::UI::WindowsAndMessaging::GWL_EXSTYLE.0
            && std::env::var_os("RUFLUENT_BACKGROUND_TEST").as_deref() == Some(std::ffi::OsStr::new("1")) {
            use windows::Win32::UI::WindowsAndMessaging::*;
            // Preserve the no-activation style when Winit reapplies its flags.
            let style = unsafe { &mut *(lparam.0 as *mut STYLESTRUCT) };
            style.styleNew |= WS_EX_NOACTIVATE.0;
        }
        if msg == windows::Win32::UI::WindowsAndMessaging::WM_WINDOWPOSCHANGING
            && std::env::var_os("RUFLUENT_BACKGROUND_TEST").as_deref() == Some(std::ffi::OsStr::new("1")) {
            use windows::Win32::UI::WindowsAndMessaging::*;
            // Windows supplies a mutable WINDOWPOS for this message.
            let pos = unsafe { &mut *(lparam.0 as *mut WINDOWPOS) };
            pos.flags |= SWP_NOACTIVATE;
            if !pos.flags.contains(SWP_NOZORDER) {
                pos.hwndInsertAfter = HWND_BOTTOM;
            }
        }""").encode()
    elif entry.name == name+"/accesskit.rs":
        # Slint 1.19 lacks a toolbar role. Consume the private role hint here,
        # never publishing it as a shared Windows AutomationId.
        source = replace(data.decode(), "AccessibleRole::Groupbox => Role::Group,", """AccessibleRole::Groupbox => {
                        match item.accessible_string_property(AccessibleStringProperty::Id).as_deref() {
                            Some("rufluent:modal-dialog" | "rufluent:dialog") => Role::Dialog,
                            Some("rufluent:alert-dialog") => Role::AlertDialog,
                            Some("rufluent:navigation") => Role::Navigation,
                            Some("rufluent:toolbar") => Role::Toolbar,
                            Some("rufluent:table") => Role::Table,
                            Some("rufluent:row" | "rufluent:grid-row" | "rufluent:grid-overscan" | "rufluent:grid-offscreen") => Role::Row,
                            Some("rufluent:grid" | "rufluent:grid-multi" | "rufluent:virtual-grid-multi") => Role::Grid,
                            Some("rufluent:gridcell") => Role::GridCell,
                            Some("rufluent:cell") => Role::Cell,
                            Some("rufluent:column" | "rufluent:column-ascending" | "rufluent:column-descending") => Role::ColumnHeader,
                            Some("rufluent:separator") => Role::Splitter,
                            _ => Role::Group,
                        }
                    },""")
        # Initialize the optional virtual selection subtree before its first enumeration.
        source = replace(source, "        let descendant_children = i_slint_core::accessibility::accessible_descendents(&item)", """
        if item.accessible_string_property(AccessibleStringProperty::Id).as_deref()
            == Some("rufluent:virtual-grid-pending") {
            item.accessible_action(&AccessibilityAction::SetValue(
                SharedString::from("rufluent:request-selection-tree")));
        }
        let descendant_children = i_slint_core::accessibility::accessible_descendents(&item)""")
        source = replace(source, "node.set_author_id(id.to_string());",
            """if matches!((role, id.as_str()), (Role::Dialog, "rufluent:modal-dialog") | (Role::AlertDialog, "rufluent:alert-dialog")) {
                node.set_modal();
            } else if role == Role::ProgressIndicator && id.as_str() == "rufluent:skeleton-busy" {
                node.set_busy();
            } else if role == Role::Row && id.as_str() == "rufluent:grid-overscan" {
                node.set_hidden();
            } else if role == Role::Row && id.as_str() == "rufluent:grid-row" {
                let parts = i_slint_core::accessibility::accessible_descendents(&item)
                    .filter_map(|cell| cell.accessible_string_property(AccessibleStringProperty::Label))
                    .filter(|text| !text.is_empty())
                    .map(|text| text.to_string())
                    .collect::<Vec<_>>();
                if !parts.is_empty() { node.set_label(parts.join(" ")); }
            } else if role == Role::Grid && id.as_str() == "rufluent:virtual-grid-multi" {
                node.set_class_name("RVirtualDataGrid");
                node.set_multiselectable();
            } else if role == Role::Grid && id.as_str() == "rufluent:grid-multi" {
                node.set_multiselectable();
            } else if role == Role::ColumnHeader {
                match id.as_str() {
                    "rufluent:column-ascending" => node.set_sort_direction(accesskit::SortDirection::Ascending),
                    "rufluent:column-descending" => node.set_sort_direction(accesskit::SortDirection::Descending),
                    _ => (),
                }
            } else if !matches!((role, id.as_str()), (Role::Grid, "rufluent:grid") | (Role::GridCell, "rufluent:gridcell") | (Role::Table, "rufluent:table") | (Role::Row, "rufluent:row") | (Role::Cell, "rufluent:cell") | (Role::Dialog, "rufluent:dialog") | (Role::Navigation, "rufluent:navigation") | (Role::Toolbar, "rufluent:toolbar") | (Role::Splitter, "rufluent:separator") | (Role::Menu, "rufluent:combo-menu") | (Role::ComboBox, "rufluent:dropdown") | (Role::EditableComboBox, "rufluent:editable-combo")) {
                node.set_author_id(id.to_string());
            }""")
        source = replace(source, "AccessibleRole::List => Role::ListBox,", """AccessibleRole::List => {
                        if item.accessible_string_property(AccessibleStringProperty::Id).as_deref() == Some("rufluent:combo-menu")
                        { Role::Menu } else { Role::ListBox }
                    },""")
        source = replace(source, "AccessibleRole::ListItem => Role::ListBoxOption,", """AccessibleRole::ListItem => {
                        let parent = item.parent_item(i_slint_core::item_tree::ParentItemTraversalMode::StopAtPopups)
                            .map(nearest_accessible_item);
                        match parent {
                            Some(p) if p.accessible_role() == i_slint_core::items::AccessibleRole::Tree => Role::TreeItem,
                            Some(p) if p.accessible_string_property(AccessibleStringProperty::Id).as_deref() == Some("rufluent:combo-menu") => Role::MenuItemCheckBox,
                            _ => Role::ListBoxOption,
                        }
                    },""")
        # Slint 1.19 has Expand and Default but no separate Collapse action.
        source = replace(source, "Action::Expand => AccessibilityAction::Expand,", """Action::Expand => AccessibilityAction::Expand,
            Action::Collapse => {
                let item = self.nodes.item_rc_for_node_id(request.target_node)?;
                if item.accessible_role() != i_slint_core::items::AccessibleRole::Combobox
                    || item.accessible_string_property(AccessibleStringProperty::Expanded).as_deref() != Some("true")
                { return None; }
                AccessibilityAction::Default
            },""")
        source = replace(source, "AccessibleRole::Combobox => Role::ComboBox,", """AccessibleRole::Combobox => {
                        if item.accessible_string_property(AccessibleStringProperty::Id).as_deref() == Some("rufluent:editable-combo")
                        { Role::EditableComboBox } else { Role::ComboBox }
                    },""")
        source = replace(source, "Role::TextInput\n            | Role::MultilineTextInput",
            "Role::TextInput\n            | Role::EditableComboBox\n            | Role::MultilineTextInput")
        source = replace(source, "Ok(numeric) if !is_text_input_role(role)",
            "Ok(numeric) if role != Role::ComboBox && !is_text_input_role(role)")
        # A shared TextInput cannot switch its Slint role at runtime. Expose
        # the enclosing control once, including when its editor takes focus.
        # The tree delegates to a row, which in turn delegates to its active
        # button. Track both indices even when only the button changes.
        source = replace(source, """                                i_slint_core::accessibility::accessible_focus_delegate_position(
                                    &parent,
                                )
                            })
                            .and_then(|position| {
                                i_slint_core::accessibility::accessible_descendents(&parent)
                                    .nth(position)
                            })""", """                                use i_slint_core::accessibility::{
                                    accessible_focus_delegate_position, accessible_descendents
                                };
                                let pos = accessible_focus_delegate_position(&parent)?;
                                let row = accessible_descendents(&parent).nth(pos)?;
                                if parent.accessible_role() == i_slint_core::items::AccessibleRole::Tree ||
                                    matches!(parent.accessible_string_property(AccessibleStringProperty::Id).as_deref(), Some("rufluent:grid" | "rufluent:grid-multi" | "rufluent:virtual-grid-multi")) {
                                    if let Some(button) = accessible_focus_delegate_position(&row)
                                        .and_then(|i| accessible_descendents(&row).nth(i))
                                    {
                                        return Some(button);
                                    }
                                }
                                Some(row)
                            })""")
        source = replace(source, "node.set_position_in_set(position_in_set);", """node.set_position_in_set(position_in_set);
            if role == Role::Row { node.set_row_index(position_in_set); }""")
        source = replace(source, "node.set_size_of_set(size_of_set);", """node.set_size_of_set(size_of_set);
            if role == Role::Grid { node.set_row_count(size_of_set); }""")
        source = replace(source, "let parent = nearest_accessible_item(focus_item);", """let mut parent = nearest_accessible_item(focus_item);
                        if parent.accessible_role() == i_slint_core::items::AccessibleRole::TextInput {
                            if let Some(wrapper) = parent.parent_item(i_slint_core::item_tree::ParentItemTraversalMode::StopAtPopups)
                                .map(nearest_accessible_item)
                                .filter(|p| p.accessible_role() == i_slint_core::items::AccessibleRole::Spinbox ||
                matches!(p.accessible_string_property(AccessibleStringProperty::Id).as_deref(), Some("rufluent:editable-combo" | "rufluent:dropdown")))
                            { parent = wrapper; }
                        }""")
        source = replace(source, "let mut node = Node::new(role);", """let mut node = Node::new(role);
        if is_text_input_role(role) && item.parent_item(i_slint_core::item_tree::ParentItemTraversalMode::StopAtPopups)
            .map(nearest_accessible_item)
            .is_some_and(|p| p.accessible_role() == i_slint_core::items::AccessibleRole::Spinbox ||
                matches!(p.accessible_string_property(AccessibleStringProperty::Id).as_deref(), Some("rufluent:editable-combo" | "rufluent:dropdown")))
        { node.set_hidden(); }""")
        # Slint represents an indeterminate progress value as an empty string.
        # Omit both the text pattern and the otherwise stale range metadata.
        source = replace(source, "_ => node.set_value(value.to_string()),", """_ if role == Role::ProgressIndicator && value.is_empty() => {
                    node.clear_min_numeric_value();
                    node.clear_max_numeric_value();
                }
                _ => node.set_value(value.to_string()),""")
        # UIA RangeValue uses the numeric property. Value must also carry
        # the actual editor text, including units and empty-state labels.
        source = replace(source, "if let Some(placeholder) =", """if role == Role::SpinButton {
            if let Some(editor) = i_slint_core::accessibility::find_text_input(item) {
                node.set_value(editor.text.get_internal().to_string());
            }
        }

        if let Some(placeholder) =""")
        data = replace(source, "node.set_toggled(if is_checked { Toggled::True } else { Toggled::False });",
            """let mixed = role == Role::CheckBox && item
                .accessible_string_property(AccessibleStringProperty::Value)
                .is_some_and(|v| v == "mixed");
            node.set_toggled(if mixed { Toggled::Mixed } else if is_checked { Toggled::True } else { Toggled::False });""").encode()
    save(target, data)
print(out/name)

# Opt-in local provider for the Windows verification host. Keep upstream notices intact.
name = "accesskit_windows-0.35.3"
digest = "2cf48dbd04039df6029473f97881c7302010896ff48fa1d967422f312f44a12c"
for entry, target, data in entries(name, digest):
    if entry.name == name + "/src/node.rs":
        source = replace(data.decode(), "    IRawElementProviderFragmentRoot,",
            """    IRawElementProviderFragmentRoot,
    IGridProvider,
    IGridItemProvider,
    ITableProvider,
    ITableItemProvider,""")
        source = replace(source, "                    match pattern_id {", """                    let grid = matches!(node.role(), Role::Table | Role::Grid);
                    match pattern_id {
                        UIA_GridPatternId if grid => return self.to_interface::<IGridProvider>().cast(),
                        UIA_TablePatternId if grid => return self.to_interface::<ITableProvider>().cast(),
                        UIA_GridItemPatternId if rf_location(node).is_some() =>
                            return self.to_interface::<IGridItemProvider>().cast(),
                        UIA_TableItemPatternId if rf_location(node).is_some() =>
                            return self.to_interface::<ITableItemProvider>().cast(),""")
        source = replace(source, "            let mut result = wrapper.get_property_value(property_id);", """
            if property_id == UIA_IsOffscreenPropertyId && node.author_id() == Some("rufluent:grid-offscreen") {
                return Ok(true.into());
            }
            let mut result = wrapper.get_property_value(property_id);""")
        source = replace(source, "            Role::GridCell => true,",
            "            Role::GridCell | Role::Row => self.node.is_selected().is_some(),")
        source = replace(source, "                let selection: Vec<_> = node", """                if node.role() == Role::Grid {
                    let selected = rf_selection(node, |r|
                        context.get_or_create_platform_node(r.id()).into_interface::<IUnknown>());
                    return Ok(safe_array_from_com_slice(&selected));
                }
                let selection: Vec<_> = node""")
        for method, selected, exclusive in [("Select","true","true"),("AddToSelection","true","false"),("RemoveFromSelection","false","false")]:
            anchor = f"fn {method}(&self) -> Result<()> {{\n            self.set_selected({selected})"
            source = replace(source, anchor, f"""fn {method}(&self) -> Result<()> {{
            if self.resolve(|n| Ok(matches!(n.role(), Role::Row | Role::GridCell)))? {{
                return self.rf_select_row({selected}, {exclusive});
            }}
            self.set_selected({selected})""")
        data = source.encode() + b"\n" + Path(__file__).with_name("windows-grid.rs").read_bytes()
    save(target, data)
print(out/name)
