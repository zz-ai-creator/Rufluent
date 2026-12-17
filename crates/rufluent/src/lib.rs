pub mod avatar;
pub mod theme;
pub mod typography;

pub const THEME: &str = include_str!("../components/RTheme.ruvue");
pub const FIELD_SURFACE: &str = include_str!("../components/RFieldSurface.ruvue");
pub const BUTTON: &str = include_str!("../components/RButton.ruvue");
pub const INPUT: &str = include_str!("../components/RInput.ruvue");
pub const SELECT: &str = include_str!("../components/RSelect.ruvue");
pub const LABEL: &str = include_str!("../components/forms/RLabel.ruvue");
pub const TEXT: &str = include_str!("../components/foundations/RText.ruvue");
pub const ICON: &str = include_str!("../components/foundations/RIcon.ruvue");
pub const DIVIDER: &str = include_str!("../components/foundations/RDivider.ruvue");
pub const COUNTER_BADGE: &str = include_str!("../components/feedback/RCounterBadge.ruvue");
pub const BADGE: &str = include_str!("../components/foundations/RBadge.ruvue");
pub const AVATAR: &str = include_str!("../components/foundations/RAvatar.ruvue");
pub const SWITCH: &str = include_str!("../components/forms/RSwitch.ruvue");
pub const CHECKBOX: &str = include_str!("../components/forms/RCheckbox.ruvue");
pub const RADIO: &str = include_str!("../components/forms/RRadio.ruvue");
pub const FIELD: &str = include_str!("../components/forms/RField.ruvue");
pub const PROGRESS_BAR: &str = include_str!("../components/feedback/RProgressBar.ruvue");
pub const RADIO_GROUP: &str = include_str!("../components/forms/RRadioGroup.ruvue");
pub const TAB: &str = include_str!("../components/navigation/RTab.ruvue");
pub const TAB_LIST: &str = include_str!("../components/navigation/RTabList.ruvue");
pub const BREADCRUMB: &str = include_str!("../components/navigation/RBreadcrumb.ruvue");
pub const BREADCRUMB_ITEM: &str = include_str!("../components/navigation/RBreadcrumbItem.ruvue");
pub const BREADCRUMB_DIVIDER: &str =
    include_str!("../components/navigation/RBreadcrumbDivider.ruvue");
pub const BREADCRUMB_BUTTON: &str =
    include_str!("../components/navigation/RBreadcrumbButton.ruvue");
pub const MENU: &str = include_str!("../components/overlay/RMenu.ruvue");
pub const MENU_SUB_TRIGGER: &str = include_str!("../components/overlay/RMenuSubTrigger.ruvue");
pub const MENU_TRIGGER: &str = include_str!("../components/overlay/RMenuTrigger.ruvue");
pub const MENU_ITEM_CHECKBOX: &str = include_str!("../components/overlay/RMenuItemCheckbox.ruvue");
pub const MENU_ITEM_RADIO: &str = include_str!("../components/overlay/RMenuItemRadio.ruvue");
pub const MENU_ITEM_SWITCH: &str = include_str!("../components/overlay/RMenuItemSwitch.ruvue");
pub const MENU_GROUP: &str = include_str!("../components/overlay/RMenuGroup.ruvue");
pub const MENU_GROUP_HEADER: &str = include_str!("../components/overlay/RMenuGroupHeader.ruvue");
pub const MENU_DIVIDER: &str = include_str!("../components/overlay/RMenuDivider.ruvue");
pub const MENU_LIST: &str = include_str!("../components/overlay/RMenuList.ruvue");
pub const MENU_ITEM: &str = include_str!("../components/overlay/RMenuItem.ruvue");
pub const MENU_POPOVER: &str = include_str!("../components/overlay/RMenuPopover.ruvue");
pub const ACCORDION: &str = include_str!("../components/disclosure/RAccordion.ruvue");
pub const ACCORDION_ITEM: &str = include_str!("../components/disclosure/RAccordionItem.ruvue");
pub const ACCORDION_HEADER: &str = include_str!("../components/disclosure/RAccordionHeader.ruvue");
pub const ACCORDION_PANEL: &str = include_str!("../components/disclosure/RAccordionPanel.ruvue");
pub const DIALOG: &str = include_str!("../components/overlay/RDialog.ruvue");
pub const DIALOG_TRIGGER: &str = include_str!("../components/overlay/RDialogTrigger.ruvue");
pub const DIALOG_SURFACE: &str = include_str!("../components/overlay/RDialogSurface.ruvue");
pub const DIALOG_BODY: &str = include_str!("../components/overlay/RDialogBody.ruvue");
pub const DIALOG_TITLE: &str = include_str!("../components/overlay/RDialogTitle.ruvue");
pub const DIALOG_CONTENT: &str = include_str!("../components/overlay/RDialogContent.ruvue");
pub const DIALOG_ACTIONS: &str = include_str!("../components/overlay/RDialogActions.ruvue");
pub const DRAWER: &str = include_str!("../components/overlay/RDrawer.ruvue");
pub const DRAWER_HEADER: &str = include_str!("../components/overlay/RDrawerHeader.ruvue");
pub const DRAWER_HEADER_TITLE: &str =
    include_str!("../components/overlay/RDrawerHeaderTitle.ruvue");
pub const DRAWER_BODY: &str = include_str!("../components/overlay/RDrawerBody.ruvue");
pub const DRAWER_FOOTER: &str = include_str!("../components/overlay/RDrawerFooter.ruvue");
pub const OVERLAY_DRAWER: &str = include_str!("../components/overlay/ROverlayDrawer.ruvue");
pub const INLINE_DRAWER: &str = include_str!("../components/overlay/RInlineDrawer.ruvue");
pub const POPOVER: &str = include_str!("../components/overlay/RPopover.ruvue");
pub const POPOVER_TRIGGER: &str = include_str!("../components/overlay/RPopoverTrigger.ruvue");
pub const POPOVER_SURFACE: &str = include_str!("../components/overlay/RPopoverSurface.ruvue");

#[cfg(test)]
mod tests {
    #[test]
    fn pilot_sources_have_templates_and_styles() {
        for component in [
            super::BUTTON,
            super::INPUT,
            super::SELECT,
            super::THEME,
            super::FIELD_SURFACE,
        ] {
            assert!(component.contains("<template>"));
            assert!(component.contains("<style scoped>"));
        }
    }
}
