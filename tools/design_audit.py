"""Check native roots and event contracts across the Rust component workspace."""
from pathlib import Path
import re
import tomllib

root = Path(__file__).resolve().parents[1]
kit = root / "crates/rufluent"
exports = tomllib.loads((kit / "Cargo.toml").read_text())["package"]["metadata"]["ruvue"]["components"]
members = tomllib.loads((root / "Cargo.toml").read_text())["workspace"]["members"]
roots = {
         "RPresenceGroup": "slot",
         "RRendererProvider": "slot",
         "RSSRProvider": "slot",
         "RIdPrefixProvider": "slot",
         "RMenuTriggerContextProvider": "slot",
         "RMenuListProvider": "slot",
         "RMenuProvider": "slot",
         "RPositioningConfigurationProvider": "slot",
         "RPopoverProvider": "slot",
         "RDataGridContextProvider": "slot",
         "RTreeItemProvider": "slot",
         "RTreeProvider": "slot",
         "RListboxProvider": "slot",
         "RComboboxProvider": "slot",
         "RCarouselProvider": "slot",
         "RAriaLiveAnnouncer": "div",
         "RAnnounceProvider": "slot",
         "RDrawerProvider": "slot",
         "RDialogProvider": "slot",
         "RPortal": "Teleport",
         "RPortalMountNodeProvider": "slot",
         "RMenuGroupContextProvider": "slot",
         "RMessageBarContextProvider": "slot",
         "RAccordionItemProvider": "slot",
         "RAccordionProvider": "slot",
         "RSwatchPickerProvider": "slot",
         "RTabListProvider": "slot",
         "RRatingItemProvider": "slot",
         "RNavCategoryItemProvider": "slot",
         "RNavCategoryProvider": "slot",
         "RNavProvider": "slot",
         "RRadioGroupProvider": "slot",
         "RFieldContextProvider": "slot",
         "RTableContextProvider": "slot", "RTableHeaderContextProvider": "slot", "RColumnIdContextProvider": "slot", "RTableRowIdContextProvider": "slot",
         "RSkeletonContextProvider": "slot", "RAvatarGroupProvider": "slot", "RBreadcrumbProvider": "slot",
         "ROverflow": "div", "ROverflowItem": "div", "ROverflowDivider": "div",
         "ROverflowReorderObserver": "span",
         "RTeachingPopover": "div", "RTeachingPopoverTrigger": "RButton",
         "RTeachingPopoverSurface": "div", "RTeachingPopoverTitle": "h2",
         "RTeachingPopoverHeader": "div", "RTeachingPopoverBody": "div", "RTeachingPopoverFooter": "div",
         "RTeachingPopoverCarousel": "div", "RTeachingPopoverCarouselCard": "div",
         "RTeachingPopoverCarouselNav": "div", "RTeachingPopoverCarouselNavButton": "button",
         "RTeachingPopoverCarouselFooter": "div", "RTeachingPopoverCarouselPageCount": "div",
         "RCarousel": "div", "RCarouselViewport": "div", "RCarouselSlider": "div",
         "RCarouselCard": "div", "RCarouselNav": "div", "RCarouselNavContainer": "div",
         "RCarouselButton": "button", "RCarouselNavImageButton": "button",
         "RCarouselNavButton": "button", "RCarouselAutoplayButton": "button",
         "RTagPicker": "div", "RTagPickerInput": "input", "RTagPickerButton": "button",
         "RTagPickerControl": "div", "RTagPickerList": "div", "RTagPickerGroup": "div",
         "RTagPickerOptionGroup": "ROptionGroup", "RTagPickerOption": "div", "RTag": "div", "RTagGroup": "div", "RInteractionTag": "div",
         "RInteractionTagPrimary": "button", "RInteractionTagSecondary": "button",
         "RToolbarRadioButton": "RToolbarButton", "RToolbarToggleButton": "RToolbarButton",
         "RToolbarRadioGroup": "RToolbarGroup", "RToolbar": "div", "RToolbarGroup": "div", "RToolbarButton": "button", "RToolbarDivider": "RDivider",
         "RAppItem": "div", "RAppItemStatic": "div", "RHamburger": "RButton",
         "RSplitNavItem": "div", "RToast": "div", "RToastTitle": "div",
         "RToastBody": "div", "RToastFooter": "div", "RToaster": "ul", "RToastTrigger": "div",
         "RFlatTree": "RTree", "RFlatTreeItem": "RTreeItem", "RColorArea": "div", "RAlphaSlider": "div", "RColorPicker": "div", "RColorSlider": "div", "RTreeRootReset": "div", "RTree": "div", "RTreeItem": "div", "RTreeItemLayout": "div",
         "RTreeItemPersonaLayout": "RTreeItemLayout",
         "RNavDrawer": "RInlineDrawer", "RNavDrawerBody": "div",
         "RNavDrawerHeader": "RDrawerHeader", "RNavDrawerFooter": "RDrawerFooter",
         "RNav": "div", "RNavItem": "div", "RNavDivider": "RDivider", "RNavSectionHeader": "h3",
         "RNavCategory": "div", "RNavCategoryItem": "div", "RNavSubItem": "RNavItem",
         "RNavSubItemGroup": "div",
         "RDataGrid": "div", "RDataGridHeader": "div", "RDataGridBody": "div",
         "RDataGridRow": "div", "RDataGridHeaderCell": "div", "RDataGridCell": "div",
         "RDataGridSelectionCell": "div",
         "RTable": "table", "RTableHeader": "thead", "RTableBody": "tbody",
         "RTableResizeHandle": "div", "RTableRow": "tr", "RTableHeaderCell": "th", "RTableCell": "td", "RTableSelectionCell": "td", "RTableCellLayout": "div", "RTableCellActions": "div",
         "RFluentProvider": "div", "RHighContrast": "RFluentProvider", "RTheme": "RFluentProvider",
         "RMessageBar": "div", "RMessageBarTitle": "span", "RMessageBarBody": "div",
         "RMessageBarActions": "div", "RMessageBarGroup": "div",
         "RDrawer": "div", "ROverlayDrawer": "div", "RInlineDrawer": "div", "RDrawerHeader": "div", "RDrawerHeaderNavigation": "nav",
         "RDrawerHeaderTitle": "div", "RDrawerBody": "div", "RDrawerFooter": "div",
         "RDialog": "div", "RDialogTrigger": "RButton", "RDialogSurface": "div",
         "RDialogTitle": "div", "RDialogBody": "div", "RDialogContent": "div", "RDialogActions": "div",
         "RTooltip": "div", "RPopover": "div", "RPopoverTrigger": "RButton", "RPopoverSurface": "div",
         "RCard": "div", "RCardHeader": "div", "RCardFooter": "div", "RCardPreview": "div",
         "RAccordion": "div", "RAccordionHeader": "button", "RAccordionItem": "div", "RAccordionPanel": "div",
         "RTab": "button", "RTabList": "div", "RBreadcrumb": "nav", "RBreadcrumbItem": "li", "RBreadcrumbDivider": "li", "RBreadcrumbButton": "div", "RMenuItemSwitch": "RMenuItem", "RMenuItemCheckbox": "RMenuItem", "RMenuItemRadio": "RMenuItem", "RMenu": "div", "RMenuTrigger": "RMenuButton", "RMenuSubTrigger": "RMenuItem", "RMenuPopover": "div", "RMenuList": "div", "RMenuItem": "button", "RMenuItemLink": "a", "RMenuGroup": "div", "RMenuSplitGroup": "div", "RMenuGroupHeader": "div", "RMenuDivider": "div", "RSplitButton": "div", "RMenuButton": "button", "RCompoundButton": "button", "RIcon": "span", "RPresenceBadge": "div", "RLink": "span", "RSlider": "div", "RSpinButton": "div", "RSelect": "div", "RSwitch": "div", "RRadio": "span", "RRadioGroup": "div", "RCheckbox": "span", "RField": "div", "RPersona": "div", "RList": "ul", "RListItem": "li", "RSwatchPicker": "div", "RSwatchPickerRow": "div", "RColorSwatch": "button", "REmptySwatch": "button", "RImageSwatch": "button", "RCombobox": "div", "RDropdown": "div", "RListbox": "div", "ROption": "div", "ROptionGroup": "div", "RRating": "div", "RRatingDisplay": "div", "RRatingItem": "span", "RAvatarGroup": "div", "RAvatarGroupPopover": "div", "RAvatarGroupItem": "div", "RAvatar": "div", "RImage": "img", "RSkeleton": "div", "RSkeletonItem": "div", "RSpinner": "div", "RProgressBar": "div", "RDivider": "div", "RCounterBadge": "RBadge", "RBadge": "div", "RText": "span", "RButton": "button", "RToggleButton": "RButton",
         "RInfoButton": "div", "RInfoLabel": "div", "RSearchBox": "div", "RInput": "div", "RTextarea": "div", "RLabel": "label"}
types = {"compositionstart": "CompositionEvent", "compositionupdate": "CompositionEvent",
         "compositionend": "CompositionEvent", "menudismiss": "Event", "announce": "Event", "pointerdown": "PointerEvent", "pointerup": "PointerEvent", "pointercancel": "PointerEvent", "search": "Event", "cancel": "Event", "pointerenter": "PointerEvent", "pointerleave": "PointerEvent", "toggle": "ToggleEvent", "animationend": "AnimationEvent", "transitionend": "TransitionEvent", "mouseover": "MouseEvent", "mouseenter": "MouseEvent", "mousemove": "MouseEvent", "mouseup": "MouseEvent", "mouseleave": "MouseEvent", "mousedown": "MouseEvent", "focusin": "FocusEvent", "focusout": "FocusEvent", "focus": "FocusEvent", "blur": "FocusEvent", "keyup": "KeyboardEvent", "keydown": "KeyboardEvent", "load": "Event", "error": "Event", "beforeinput": "InputEvent", "input": "InputEvent", "change": "Event", "click": "PointerEvent"}
errors = []
listeners = 0
component_listeners = 0


def check(condition, source, message):
    if not condition:
        errors.append(f"{source.relative_to(root)}: {message}")


def measured_arrow(source):
    watch = source.split("fn watch<", 1)[-1].split("fn side(", 1)[0]
    return all(part in watch for part in (
        'panel.query_selector(".tip")', 'tip.computed_style()?.width?',
        'position(placed, client, edge)?', 'start_offset(&placed, client[0], panel.offset_width()?, edge, rtl)',
    ))


def picker_editor(template):
    """Require the labelled editor itself to own the flex slot and the list relationship."""
    tag = re.fullmatch(r'\s*<template>\s*<input((?:\s+[^\s=<>]+="[^"]*")+?)\s*/>\s*', template)
    if not tag:
        return False
    attrs = re.findall(r'\s+([^\s=<>]+)="([^"]*)"', tag[1])
    fields = dict(attrs)
    expected = {
        "type": "text", "role": "combobox", ":id": "picker_editor",
        ":aria-label": "aria_label", ":aria-controls": "picker_list",
        ":aria-activedescendant": "box_active", ":aria-expanded": "picker_open",
        ":value": "picker_query",
    }
    keys = [name.removeprefix(":").split(".", 1)[0] for name, _ in attrs]
    # Static class plus :class is a normal combination. A second role, label,
    # value or input listener on the same editor would be ambiguous.
    return (len(fields) == len(attrs) and expected.items() <= fields.items()
            and all(keys.count(key.removeprefix(":")) == 1 for key in (*expected, "@input"))
            and bool(fields.get("@input", "").strip()))


def inspect(source, name=None):
    global listeners, component_listeners
    body = source.read_text(encoding="utf-8")
    template, script = body.split("</template>\n<script", 1)
    check('lang="rust"' in script, source, "expected a Rust script")
    if name:
        tag = re.search(r"<template>\s*<(\w+)", template).group(1)
        expected = "RText" if source.parent.name == "typography" and name != "RText" else roots.get(name)
        check(expected == tag, source, f"review public root {tag} for {name}")
        if expected == "slot":
            check(template.split("<template>")[1].strip() == "<slot/>" and "fn provide_" in script,
                  source, "providers must contribute values without introducing layout nodes")
        if name == "ROverflow":
            check("ObservationKind::BorderBox" in script and "client_width()" in script and "Emit::More(" in script,
                  source, "observe measured capacity and expose the hidden command list")
        if name.startswith("RDataGrid") and name != "RDataGridContextProvider":
            role = {"RDataGrid": "grid", "RDataGridHeader": "rowgroup", "RDataGridBody": "rowgroup",
                    "RDataGridRow": "row", "RDataGridHeaderCell": "columnheader", "RDataGridCell": "gridcell",
                    "RDataGridSelectionCell": "gridcell"}[name]
            check(f'role="{role}"' in template, source, "keep explicit grid semantics")
            if name == "RDataGridSelectionCell":
                check(template.count(':input-tab-index=') == 2 and ':tabindex=' not in template,
                      source, "keep focus on the native selection controls")
            elif role == "columnheader":
                root_tag = re.search(r"<div\b[^>]*>", template)[0]
                controls = re.findall(r"<button\b[^>]*>", template)
                check(':aria-sort="direction"' in root_tag and ':tabindex="order"' in root_tag,
                      source, "keep sort state and static focus on the column header")
                check(len(controls) == 1 and all(attr in controls[0] for attr in
                      ('v-if="enabled"', 'type="button"', ':tabindex="button_order"')),
                      source, "use one native button for an enabled sort header")
                check("if enabled(props, ctx) { return None; }" in script and
                      "if !enabled(props, ctx) { return None; }" in script,
                      source, "avoid duplicate tab stops and omit sort state on static columns")
            elif role == "gridcell":
                check(':tabindex=' in template and '<button' not in template, source, "keep non-button cell focus")
            if role == "grid":
                check('@keydown=' in template and '@focusin=' in template, source, "delegate cell navigation")
        if name in ("RCarouselNavButton","RCarouselNavImageButton","RTeachingPopoverCarouselNavButton"):
            check('role="tab"' in template and ':aria-selected=' in template and ':tabindex=' in template,
                  source, "expose carousel page selection and a single tab stop")
        if name in ("RCarousel","RCarouselCard","RCarouselNav","RCarouselSlider"):
            role = {"RCarousel":"region","RCarouselCard":"tabpanel","RCarouselNav":"tablist","RCarouselSlider":"group"}[name]
            check(f'role="{role}"' in template and ':aria-label=' in template, source, "preserve carousel semantics")
        if name == "RCarouselAutoplayButton":
            check(':aria-pressed=' in template, source, "expose playback state")
        if name == "RTagPickerInput":
            check(picker_editor(template), source, "use one labelled native editor as the picker root")
        if name in ("RTagPickerInput", "RTagPickerButton"):
            check('role="combobox"' in template and ':aria-activedescendant=' in template
                  and ':aria-controls=' in template and ':aria-expanded=' in template,
                  source, "preserve picker trigger semantics")
        if name == "RTagPickerControl":
            check(':aria-owns=' in template and '<slot' in template, source, "link popup to its owner")
        if name in ("RTagPickerList", "RTagPickerGroup"):
            check('role="listbox"' in template and '<slot' in template, source, "preserve list semantics")
        if name in ("RDropdown", "RCombobox"):
            element = "button" if name == "RDropdown" else "input"
            trigger = re.search(fr"<{element}\b[^>]*>", template)
            check(trigger and all(field in trigger.group() for field in (
                'role="combobox"', ':aria-expanded=', ':aria-controls=', ':aria-activedescendant=',
                ':disabled=', '@keydown=')), source, "keep the native combobox owner")
            if name == "RDropdown":
                check('@blur=' in trigger.group(), source, "dismiss on trigger blur")
            else:
                check('@focus=' in trigger.group() and '@blur=' in trigger.group() and '@focusout=' in template
                      and 'related_target()' in script and '.contains(' in script,
                      source, "preserve focus inside the editable combobox")
                # :value.prop delegates rejected edits and selection reconciliation
                # to the native value setter during the controlled render.
                values = re.findall(r'\s(:?value(?:\.\w+)?)="([^"]*)"', trigger.group())
                check(values == [(":value.prop", "caption")] and "event.target().value" in script,
                      source, "bind the native value property to the current caption")
                check("combobox-selection" not in script and "initial_range" not in script
                      and not re.search(r'\.\s*set_selection_range\s*\(', script),
                      source, "do not move the caret after controlled value reconciliation")
            popup = re.search(r'<div\b[^>]*:id="box_id"[^>]*>', template)
            if name == "RCombobox":
                roles = popup and ':role="box_role"' in popup.group()
                logic = " ".join(script.split())
                check(roles and 'props.multiselect.unwrap_or(false)' in logic
                      and 'if provide_box_multiple(props) { "menu" } else { "listbox" }' in logic,
                      source, "keep menu for multiple selection and listbox for single selection")
            else:
                check(popup and 'role="listbox"' in popup.group(), source, "keep the dropdown listbox")
            check('popover="manual"' in template
                  and all(f'src="./{sheet}.css"' in body for sheet in ("editor","listbox","combobox")),
                  source, "share native popup, editor and list styling")
            if name == "RCombobox":
                check('@input=' in trigger.group() and 'InputEvent' in script and
                      'type="text"' in trigger.group(), source, "preserve editable input events")
        if name in ("RColorSwatch", "RImageSwatch", "REmptySwatch"):
            check(all(field in template for field in ('type="button"', ':role=', ':tabindex=', ':aria-checked='))
                  and 'src="./swatch-size.css"' in body, source, "keep native swatch navigation and shared sizing")
            if name != "REmptySwatch":
                check(':aria-selected=' in template and ':data-color=' in template and 'src="./swatch.css"' in body,
                      source, "preserve swatch payload and shared selection styles")
        if name in ("RInfoButton", "RPopoverSurface", "RTeachingPopoverSurface"):
            check('src="./popover.css"' in body, source, "share popover surface styling")
        if name in ("RInfoButton", "RTeachingPopoverSurface"):
            check('class="edge"' in template, source, "share popover arrow clipping")
        if name in ("RPopoverSurface", "RTooltip"):
            check('src="./overlay-arrow.css"' in body and all(part in template for part in (
                'class="tip"', 'class="tipEdge"', ':data-side="side"', 'left: arrow_x', 'top: arrow_y')),
                source, "share the measured arrow and its clipped edge")
        if name in ("RPopover", "RTooltip", "RInfoButton"):
            align = "Start" if name == "RInfoButton" else "Center"
            check(f'Alignment::{align}' in script and 'Some([x, y]) = arrow' in script,
                  source, "consume the shared arrow placement")
            check('crate::arrow::watch(' in script and 'crate::arrow::stop(' in script,
                  source, "track overlay placement and release subscriptions on close")
        if name == "RInfoButton":
            check(all(key in template for key in ('<button type="button"', ':aria-expanded=', '<dialog ',
                  'role="note"', 'tabindex="-1"', 'autofocus', '@focusout=')),
                  source, "keep the trigger and focusable note distinct")
        if name == "RInfoLabel":
            check('<RLabel ' in template and '<RInfoButton ' in template and ':label-id=' in template,
                  source, "preserve the caption and accessible button name")
        if name == "RSearchBox":
            check('<input type="search"' in template and 'type="button"' in template and
                  'tabindex="-1"' in template and 'aria-label="clear"' in template and
                  '@keydown' not in template, source, "use native search editing and an accessible clear action")
        if name in ("RInput", "RTextarea", "RSearchBox"):
            element = "textarea" if name == "RTextarea" else "input"
            editor = re.search(fr"<{element}\b[^>]*>", template)
            check(editor and all(key in editor.group() for key in
                  ('v-model="model_value"', ':disabled=', ':readonly=', ':aria-invalid=')),
                  source, "preserve native editor behavior")
            check('src="./editor.css"' in body, source, "share editor CSS")
        if name in ("RCheckbox", "RRadio"):
            native = re.search(r"<input\b[^>]*>", template)
            kind = name[1:].lower()
            check(native and all(field in native.group() for field in (
                f'type="{kind}"', ':checked=', ':disabled=', ':required=', '@change=')),
                source, "preserve the native choice control")
            check('<RLabel ' in template and 'src="./choice.css"' in body, source,
                  "share the choice styling and native label association")
        if name in ("RButton", "RCompoundButton", "RMenuButton"):
            check('src="./button.css"' in body and ':data-appearance=' in template
                  and ':data-size=' in template and ':data-shape=' in template,
                  source, "share button styling and preserve mutually exclusive variants")
            check('<slot name="icon"' in template and 'aria-hidden="true"' in template
                  and ':aria-label=' in template
                  and (('<slot name="menuIcon"' in template and ':aria-expanded=' in template)
                       if name == "RMenuButton" else ':data-icon-position=' in template),
                  source, "keep decorative icons separate from button names")
        if name == "RToggleButton":
            check('v-if="!!$slots.icon"' in template and 'v-if="!!$slots.default"' in template
                  and '<slot name="icon"' in template,
                  source, "forward only the slots supplied by the caller")
        if name == "RMessageBar":
            check('role="group"' in template and ':aria-labelledby="title_id"' in template
                  and 'name="icon"' in template and 'aria-hidden="true"' in template
                  and 'node.announce(' in script and 'node.scroll_width()' in script
                  and 'ObservationKind::BorderBox' in script, source, "preserve group semantics and announcement")
        if name == "RPortal":
            check('<Teleport :to="destination" defer>' in template and template.count('@click="route"') == 2
                  and "stop_propagation" not in script and "prevent_default" not in script,
                  source, "forward the original click on both outlets without overriding DOM defaults")
        if name == "RMessageBarTitle":
            check(':id="title_id"' in template and 'message_title_id' in script,
                  source, "associate each message with its own title")
        if name == "RInlineDrawer":
            check('<template v-if="mounted_panel"><slot/></template>' in template and
                  '@animationend.self=' in template and 'unmount_on_close' in script,
                  source, "retain drawer children through exit and honor unmount-on-close")
        if name == "RDrawerHeaderTitle":
            check('<h2 :id="title_id"><slot/></h2>' in template and '<slot name="action"/>' in template,
                  source, "keep the drawer action outside the heading")
        if name == "RMenuSubTrigger":
            check('aria-haspopup="menu"' in template and ':aria-expanded="expanded"' in template
                  and 'event.default_prevented()' in script and 'name="submenuIndicator"' in template,
                  source, "preserve submenu state, cancellation and indicator")
        if name == "RMenu":
            check('popover="auto"' in template and 'v-model="open"' in template
                  and 'event.default_prevented()' in script, source, "preserve menu dismissal and cancellation")
        if name in ("RMenuItemCheckbox", "RMenuItemSwitch", "RMenuItemRadio"):
            role = "menuitemcheckbox" if name == "RMenuItemSwitch" else name[1:].lower()
            if name == "RMenuItemSwitch":
                check(':switch-indicator="true"' in template, source, "use the shared menu switch indicator")
            check(f'choice-role="{role}"' in template and all(f':{key}="{key}"' in template
                  for key in ("name", "value", "checked", "disabled")), source, "forward menu choice semantics")
        if name == "RMenuList":
            check('role="menu"' in template and '@focusin="entered"' in template
                  and 'fn provide_list_stop(' in script and 'ctx.menu_trigger_id.is_none()' in script
                  and 'self.current = item.id()' in script and 'st.current.clear()' in script,
                  source, "remember focus only for inline menus and reset stale entries")
        if name in ("RMenuItem", "RMenuItemLink"):
            check(':tabindex="tab_stop"' in template and 'fn tab_stop(' in script
                  and 'ctx.list_stop' in script and 'id.is_empty()' in script,
                  source, "share the menu list tab stop across commands and links")
        if name == "RMenuItemLink":
            check('role="menuitem"' in template and ':href=' in template
                  and 'id == &self.item_id' in script and 'else { -1 }' in script
                  and '@keyup.space=' in template and ':aria-disabled=' in template,
                  source, "preserve menu link semantics and native keyboard activation")
        if name == "RMenuItem":
            check(':role="kind"' in template and ':aria-checked="selection"' in template and '"menuitem"' in script and ':aria-disabled=' in template
                  and 'id == self.effective_id(props)' in script and 'None if standalone(ctx) => 0' in script
                  and '_ => -1' in script
                  and 'ctx.list_standalone.unwrap_or(false)' in script, source, "preserve menu item keyboard navigation")
        if name == "RTagGroup":
            check('role="toolbar"' in template and ':aria-disabled=' in template and
                  '@keydown=' in template and '@focusin=' in template and '@click=' in template,
                  source, "keep tag focus and command handling on the group")
        if name in ("RTag", "RInteractionTagPrimary", "RInteractionTagSecondary"):
            check('<button ' in template and 'type="button"' in template and
                  ':disabled=' in template and ':tabindex=' in template, source,
                  "use a native button for each tag action")
            if name == "RInteractionTagSecondary":
                check(':aria-labelledby=' in template and ':aria-pressed=' not in template,
                      source, "name the removal action with its primary label")
            else:
                check(':aria-pressed=' in template, source, "preserve optional tag selection")
        if name == "RToolbar":
            check('role="toolbar"' in template and ':aria-orientation=' in template and
                  '@keydown=' in template and 'tabindex=' not in template, source,
                  "expose toolbar orientation and delegate navigation to its buttons")
        if name == "RToolbarButton":
            check('type="button"' in template and ':disabled=' in template and
                  ':tabindex=' in template and '@keydown' not in template, source,
                  "preserve native activation and sequential focus")
        if name in ("RToolbarToggleButton", "RToolbarRadioButton"):
            radio = name == "RToolbarRadioButton"
            check(('role="radio"' in template) == radio and
                  (':aria-checked=' in template) == radio and
                  (':aria-pressed=' in template) != radio and
                  all(f':{k}="{k}"' in template for k in ("name", "value", "disabled")),
                  source, "keep toggle and radio semantics distinct")
        if name == "RToolbarRadioGroup":
            check('role="radiogroup"' in template and ':aria-label=' in template, source,
                  "expose the radio group name")
        if name == "RSplitButton":
            check("<RButton " in template and "<RMenuButton " in template
                  and ':aria-labelledby="labelled_by"' in template
                  and "Emit::PrimaryClick(event)" in script and "Emit::MenuClick(event)" in script,
                  source, "preserve distinct button targets and the menu name fallback")
        if name == "RCompoundButton":
            check('<slot name="secondaryContent">' in template and '<slot name="icon"' in template
                  and ':aria-disabled=' in template and ':disabled=' in template,
                  source, "preserve secondary and icon slots and both disabled modes")
        if name == "RDialog":
            check('<dialog ' in template and '@cancel' in template and 'v-model=' in template,
                  source, "retain native modal cancellation")
        if name == "RDialogTitle":
            check('<h2 :id="title_id"><slot/></h2>' in template and
                  template.find('<slot name="action"') > template.find('</h2>'),
                  source, "keep title actions outside the labelled heading")
        if name == "RDialogSurface":
            check(':role="surface_role"' in template and '"alertdialog"' in body
                  and '"dialog"' in body and 'aria-modal="true"' in template
                  and ':aria-labelledby=' in template, source, "associate the modal with its heading")
        if name == "RTooltip":
            check(all(part in template for part in (
                '<slot ', ':aria-label=', ':aria-describedby=', 'popover="hint"', 'role="tooltip"',
                '@pointerenter=', '@pointerleave=', '@focus=', '@blur=')),
                source, "keep tooltip relationships and standard trigger listeners")
        if name == "RIcon":
            check('role="img"' in template and ':aria-label=' in template
                  and ':aria-hidden=' in template and '<slot/>' in template
                  and 'tabindex=' not in template and '@click=' not in template,
                  source, "keep icon content projected, non-interactive and decorative when unnamed")
        if name == "RPresenceBadge":
            check('role="img"' in template and ':aria-label="identity"' in template
                  and '<slot name="icon">' in template and template.count('<svg ') == 1,
                  source, "preserve the named image and shared icon slot")
        if name in ("RLink", "RBreadcrumbButton"):
            check('<a v-if="anchor"' in template and ':href="destination"' in template
                  and '<button v-if="!anchor"' in template and 'type="button"' in template
                  and template.count('@click="forward"') == 2 and "event.prevent_default()" in script,
                  source, "keep native anchors, button actions and disabled activation guards")
        if name == "RTreeRootReset":
            check('<slot/>' in template and all('provide_parent_' + field in script
                  for field in ('level', 'mode', 'items', 'checked', 'open', 'size', 'stop', 'delegated')),
                  source, "reset inherited tree context and coordinate the tab stop")
        if name == "RTree":
            check(all(a in template for a in (':role="tree_role"', '@click="clicked"', '@focusin="entered"', '@keydown="navigate"'))
                  and 'event.default_prevented()' in script and 'input.click()' in script,
                  source, "keep delegated tree navigation and native selector activation")
        if name == "RTreeItem":
            check(all(a in template for a in ('role="treeitem"', ':aria-expanded=', ':aria-level=', ':tabindex=', ':aria-selected=', ':aria-checked=')),
                  source, "preserve tree item semantics and explicit focus order")
        if name == "RColorArea":
            check(template.count('type="range"') == 2 and template.count(':aria-label=') == 2
                  and '@pointerdown.prevent.stop=' in template and '@keydown=' in template,
                  source, "preserve two labeled native axes and keyboard and drag input")
        if name == "RColorPicker":
            check('@input="changed"' in template and '<slot/>' in template,
                  source, "receive native range events from slotted sliders")
        if name == "RAlphaSlider":
            check('AlphaChange(' in script and ':data-channel=' in template,
                  source, "emit opacity changes and identify the picker channel")
        if name in ("RColorSlider", "RAlphaSlider"):
            check(all(a in template for a in ('type="range"', ':value="current"', ':aria-label=', '@input="slide"', 'backgroundImage: gradient')),
                  source, "use a native color range and a CSS gradient")
        if name == "RSlider":
            native = re.search(r"<input\b[^>]*>", template)
            check(native and all(key in native.group() for key in (
                'type="range"', ':min=', ':max=', ':step=', ':value=', ':disabled=', '@input=')),
                source, "preserve native range input and its value constraints")
        if name == "RSpinButton":
            editor = re.search(r"<input\b[^>]*>", template)
            check(editor and all(attr in editor.group() for attr in (
                'type="text"', 'role="spinbutton"', ':aria-valuemin=', ':aria-valuemax=',
                ':aria-valuenow=', ':value.prop="display"', '@input=', '@blur=', '@keydown=')),
                source, "preserve spin editor, range and native events")
            check(".set_value(" not in script, source, "publish step changes through the bound editor value")
            check(len(re.findall(r'<button\b[^>]*tabindex="-1"[^>]*@mousedown=', template)) == 2,
                  source, "keep both step buttons out of sequential focus")
        if name == "RAccordionHeader":
            check(all(token in template for token in ('type="button"', ':aria-expanded=', ':aria-disabled=', ':disabled=')),
                  source, "preserve native header activation and focusable locking")
        if name == "RAccordion":
            check("event.default_prevented()" in script and 'node.closest(".accordion")' in script,
                  source, "respect cancellation and nested accordion ownership")
        if name in ("RAccordionPanel", "RTree"):
            check(':inert=' in template and '@animationend.self="finish"' in template
                  and "event.animation_name()" in script and ".scroll_height()" in script,
                  source, "measure full content and finish only the panel's own animation")
        if name == "RSelect":
            native = re.search(r"<select\b[^>]*>", template)
            check(native and all(field in native.group() for field in (
                ':value=', ':disabled=', ':required=', ':aria-invalid=', '@change=')),
                source, "preserve native select behavior")
            check('<slot/></select>' in template and 'src="./editor.css"' in body,
                  source, "project native options and share field CSS")
        if name == "RRadioGroup":
            check('role="radiogroup"' in template and '<slot' in template,
                  source, "preserve radio group semantics and projection")
        if name == "RImage":
            check(':src="src"' in template and ':alt="alt"' in template and "enum Emit" not in script,
                  source, "forward native image properties and events")
        if name == "RLabel":
            check(':for="html_for"' in template, source, "use label association")
        if name == "RToggleButton":
            check(':aria-pressed=' in template and "event.default_prevented()" in script,
                  source, "preserve selection semantics and cancellation")
        emit = re.search(r"enum\s+Emit\s*\{([^}]*)}", script, re.S)
        if emit:
            for event, args in re.findall(r"(\w+)\s*\(([^)]*)\)", emit[1]):
                if event.lower() in types:
                    check(name in ("RToggleButton", "RLink", "RBreadcrumbButton", "RMenuSubTrigger", "RNavItem", "RTableResizeHandle", "RPortal") and event == "Click" and args == "PointerEvent"
                          and "Emit::Click(event)" in script,
                          source, f"review native event emission {event}")
    for listener in re.finditer(r'@([\w:-]+)(?:\.[\w-]+)*="([^"]+)"', template):
        kind, action = listener.groups()
        tag = template[template.rfind("<", 0, listener.start()):template.index(">", listener.end())]
        if tag.startswith("<RDataGrid ") and kind in ("sort-change", "update:sort-column", "update:sort-direction"):
            params = r"\w+: String, \w+: String" if kind == "sort-change" else r"\w+: String"
            check(re.search(rf"fn {re.escape(action)}\(&mut self, {params}\)", script),
                  source, f"check data grid {kind} payload")
            component_listeners += 1
            continue
        if tag.startswith(("<RTree ", "<RFlatTree ")) and kind in ("open-change", "checked-change", "update:checked-items", "update:open-items"):
            args = r"\w+: Vec<String>" if kind.startswith("update:") else r"\w+: String, \w+: bool"
            check(re.search(rf"fn {re.escape(action)}\(&mut self, {args}\)", script),
                  source, "expected tree item request or complete change set")
            component_listeners += 1
            continue
        if kind == "open-change" and tag.startswith(("<RDialog ", "<ROverlayDrawer ", "<RDrawer ")):
            check(re.search(rf"fn {action}\(&mut self, \w+: bool, \w+: String\)", script),
                  source, "expected dialog visibility and reason")
            component_listeners += 1
            continue
        if kind in ("open-change", "visible-change"):
            components = ("<RTeachingPopover ", "<RTagPicker ", "<RCombobox ", "<RDropdown ", "<RPopover ", "<RAvatarGroupPopover ", "<RInfoButton ", "<RInfoLabel ") if kind == "open-change" else ("<RTooltip ",)
            check(tag.startswith(components) and re.search(
                  rf"fn {action}\(&mut self, \w+: bool\)", script),
                  source, "expected a boolean visibility request")
            component_listeners += 1
            continue
        if kind == "color-change":
            payload = r"\w+:\s*String,\s*\w+:\s*f64" if tag.startswith("<RColorPicker ") else r"\w+:\s*f64,\s*\w+:\s*f64,\s*\w+:\s*f64"
            check(tag.startswith(("<RColorSlider ", "<RColorPicker ", "<RColorArea ")) and
                  re.search(rf"fn {action}\(&mut self,\s*{payload}\)", script),
                  source, "expected a picker channel and value or an HSV triple")
            component_listeners += 1
            continue
        if kind == "selection-change" and tag.startswith("<RSwatchPicker "):
            check(re.search(rf"fn {action}\(&mut self, \w+: String, \w+: String\)", script),
                  source, "expected swatch value and color or image")
            component_listeners += 1
            continue
        if kind == "selection-change" and tag.startswith("<RList "):
            check(re.search(rf"fn {action}\(&mut self, \w+: Vec<String>\)", script),
                  source, "expected list selection request")
            component_listeners += 1
            continue
        if kind == "action" and tag.startswith("<RListItem "):
            check(re.search(rf"fn {action}\(&mut self, \w+: String\)", script),
                  source, "expected list item action")
            component_listeners += 1
            continue
        if tag.startswith("<RTableResizeHandle ") and kind in ("resize", "finish"):
            arg = r", \w+: i32" if kind == "resize" else r", tasks: &mut Tasks<Self>"
            check(re.search(rf"fn {action}\(&mut self{arg}\)", script),
                  source, f"check table {kind} handler")
            component_listeners += 1
            continue
        if tag.startswith("<RTeachingPopover ") and kind in ("primary", "secondary"):
            args = ""
            check(re.search(rf"fn {action}\(&mut self{args}\)", script), source, "check teaching callback signature")
            component_listeners += 1
            continue
        if tag.startswith("<RTeachingPopoverCarousel ") and kind in ("value-change", "finish"):
            check(re.search(rf"fn {action}\(&mut self, \w+: String\)", script), source, "expected a page value")
            component_listeners += 1
            continue
        if kind == "active-index-change" and tag.startswith("<RCarousel "):
            check(re.search(rf"fn {action}\(&mut self, \w+: i32\)", script), source, "expected a page index")
            component_listeners += 1
            continue
        if kind == "option-select" and tag.startswith(("<RListbox ", "<RDropdown ", "<RCombobox ", "<RTagPicker ")):
            check(re.search(rf"fn {action}\(&mut self, \w+: String, \w+: Vec<String>\)", script),
                  source, "expected option value and requested selection")
            component_listeners += 1
            continue
        if kind == "more" and tag.startswith("<ROverflow "):
            check(re.search(rf"fn {action}\(&mut self, \w+: Vec<String>\)", script),
                  source, "expected an overflow request with ordered hidden item IDs")
            component_listeners += 1
            continue
        if kind == "selection-change" and tag.startswith("<RDataGrid "):
            check(re.search(rf"fn {action}\(&mut self, \w+: Vec<String>\)", script),
                  source, "expected a grid selection request with ordered row IDs")
            component_listeners += 1
            continue
        if kind == "selection-change":
            check(tag.startswith("<RCard ") and re.search(
                  rf"fn {action}\(&mut self, \w+: bool\)", script),
                  source, "expected a card selection request")
            component_listeners += 1
            continue
        if kind == "item-toggle":
            check(tag.startswith("<RAccordion ") and re.search(
                  rf"fn {action}\(&mut self, \w+: String, \w+: Vec<String>\)", script),
                  source, "expected accordion value and requested open items")
            component_listeners += 1
            continue
        if kind in ("nav-item-select", "nav-category-item-toggle") and tag.startswith(("<RNav ", "<RNavDrawer ")):
            check(re.search(rf"fn {action}\(&mut self, \w+: String\)", script),
                  source, "expected navigation value notification")
            component_listeners += 1
            continue
        if kind == "exited" and tag.startswith("<RMessageBar "):
            method = re.escape(action.removesuffix("()"))
            check(re.search(rf"fn {method}\(&mut self\)", script),
                  source, "expected a payload-free message exit notification")
            component_listeners += 1
            continue
        if kind in ("dismiss", "dismiss-all") and tag.startswith("<RToaster "):
            method = re.escape(action.removesuffix("()"))
            args = r", \w+: String" if kind == "dismiss" else ""
            check(re.search(rf"fn {method}\(&mut self{args}\)", script),
                  source, "expected toast dismissal by ID or dismissal of all items")
            component_listeners += 1
            continue
        if kind in ("tag-select", "dismiss") and tag.startswith("<RTagGroup "):
            check(re.search(rf"fn {action}\(&mut self, \w+: String\)", script),
                  source, "expected tag value notification")
            component_listeners += 1
            continue
        if kind == "tab-select":
            check(tag.startswith("<RTabList ") and re.search(
                rf"fn {action}\(&mut self, \w+: String\)", script),
                source, "expected selected tab value")
            component_listeners += 1
            continue
        if kind == "checked-value-change":
            check(tag.startswith(("<RMenu ", "<RToolbar ")) and re.search(
                rf"fn {action}\(&mut self, \w+: String, \w+: Vec<String>\)", script),
                source, "expected group name and selected values")
            continue
        if kind.startswith("update:"):
            continue
        if kind in ("action-click", "toggle-click"):
            check(tag.startswith("<RSplitNavItem "), source, "expected split navigation action")
            component_listeners += 1
            kind = "click"
        elif kind in ("primary-click", "menu-click"):
            check(tag.startswith("<RSplitButton "), source, f"review split button listener {kind}")
            component_listeners += 1
            kind = "click"
        else:
            listeners += 1
            check(kind in types, source, f"review event {kind}")
        if action == "!$event.defaultPrevented && $event.currentTarget.click()":
            check(kind == "keyup" and tag.startswith("<a ") and "@keyup.space=" in tag,
                  source, "guard native link activation on Space release")
            continue
        if kind in ("input", "change", "search") and action.endswith("($event.target.value)"):
            handler = action.split("(")[0]
            check(re.search(rf"fn {handler}\(&mut self, \w+: String\)", script),
                  source, "accept the original target value as a string")
            continue
        if kind == "toggle" and action.endswith("($event.newState)"):
            handler = action.split("(")[0]
            check(tag.startswith("<dialog ") and re.search(
                rf"fn {handler}\(&mut self, \w+: String,", script), source, "expected ToggleEvent.newState")
            continue
        if kind == "animationend" and action.endswith("($event.animationName)"):
            projection = re.fullmatch(r"(\w+)\(\$event\.animationName\)", action)
            check(projection and re.search(
                rf"\bfn\s+{projection[1]}\s*\(&mut self,\s*(?:\w+:\s*&Props,\s*)?\w+:\s*String\s*\)", script),
                source, "expected AnimationEvent.animationName as a string")
            continue
        # Calls without $event deliberately discard the event.
        if "(" in action and "$event" not in action:
            continue
        for call in action.split(";"):
            method = call.strip().split("(")[0]
            signature = re.search(fr"\bfn\s+{method}\s*\(([^)]*)\)", script)
            expected_type = types.get(kind)
            if kind == "input" and name == "RColorPicker":
                expected_type = "Event"
            if kind == "input" and re.match(
                    r'<(?:R(?:Checkbox|Radio|Switch|Select|Slider)\b|select\b|'
                    r'input\b[^>]*\stype="(?:range|checkbox|radio)")', tag):
                expected_type = "Event"
            check(signature and re.search(fr":\s*{expected_type}\b", signature[1]),
                  source, f"check {kind} callback {method}")
            if signature and "(" not in call:
                # The Rust view injects a read-only component context separately.
                args = [p for p in signature[1].split(",") if ":" in p
                        and not re.fullmatch(r"\s*tasks\s*:\s*&mut Tasks<Self>\s*", p)
                        and not re.fullmatch(r"\s*ctx\s*:\s*&Inject\s*", p)
                        and not re.fullmatch(r"\s*props\s*:\s*&Props\s*", p)]
                check(len(args) == 1, source, f"{method} should take one event")


if __name__ == "__main__":
    arrow = kit / "src/arrow.rs"
    check(measured_arrow(arrow.read_text(encoding="utf-8")), arrow,
          "use the untransformed CSS edge for both arrow and surface placement")
    for name, relative in exports.items():
        inspect(kit / relative, name)
    consumers = [root / m / "src" / "App.rv" for m in members if m.startswith(("apps/", "examples/"))]
    for path in consumers:
        inspect(path)
        for fixture in sorted(path.parent.rglob("*.rv")):
            if fixture != path:
                inspect(fixture)
    if errors:
        raise SystemExit("\n".join(errors))
    print(f"{len(exports)} exports, {len(consumers)} consumers, {listeners} native listeners, {component_listeners} component listeners")
