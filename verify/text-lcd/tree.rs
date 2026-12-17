mod replay;
use replay::replay;
use std::{env, path::PathBuf};
mod actions {
    slint::slint! {
        #[edition = "1.19"]
        export { TreeActionsDemo } from "../../gallery/only-tree-actions.slint";
    }
}
mod tree {
    slint::slint! {
    #[edition = "1.19"]
    export { TreeDemo } from "../../gallery/only-tree.slint";
    }
}
mod select {
    slint::slint! {
    #[edition = "1.19"]
    export { TreeSelectDemo } from "../../gallery/only-tree-select.slint";
    }
}
// The .NET UIAutomationClient used by PowerShell does not expose FullDescription.
// Query the same test window via the Windows 10 UI Automation interface.
fn describe(handle: usize) -> windows::core::Result<()> {
    use windows::{
        core::Interface,
        Win32::{Foundation::HWND, System::Com::*, UI::Accessibility::*},
    };
    // SAFETY: this short-lived probe owns the COM apartment. All interfaces
    // are dropped inside the closure before the apartment is uninitialized.
    unsafe {
        CoInitializeEx(None, COINIT_MULTITHREADED).ok()?;
        let result = (|| {
            let automation: IUIAutomation =
                CoCreateInstance(&CUIAutomation8, None, CLSCTX_INPROC_SERVER)?;
            let window = automation.ElementFromHandle(HWND(handle as *mut _))?;
            let nodes =
                window.FindAll(TreeScope_Descendants, &automation.CreateTrueCondition()?)?;
            for i in 0..nodes.Length()? {
                let node = nodes.GetElement(i)?;
                if node.CurrentControlType()? == UIA_TreeItemControlTypeId {
                    let item: IUIAutomationElement6 = node.cast()?;
                    println!("{}|{}", node.CurrentName()?, item.CurrentFullDescription()?);
                }
            }
            Ok(())
        })();
        CoUninitialize();
        result
    }
}
fn main() -> Result<(), slint::PlatformError> {
    let mut args = env::args().skip(1);
    let first = args.next().unwrap();
    if first == "--describe" {
        describe(args.next().unwrap().parse().unwrap()).unwrap();
        return Ok(());
    }
    let dir = PathBuf::from(first);
    let run = args.next().unwrap();
    let suite = args.next().unwrap();
    let dark = args.next().unwrap() == "1";
    let small = args.next().unwrap() == "1";
    let rtl = args.next().unwrap() == "1";
    let style = args.next().unwrap();
    if suite == "tree-actions" {
        let ui = actions::TreeActionsDemo::new()?;
        ui.set_dark(dark);
        ui.set_small(small);
        ui.set_rtl(rtl);
        ui.set_selectable(style == "combined");
        ui.set_disable_edit(style == "disabled");
        ui.set_disable_delete(style == "disabled");
        ui.set_focusable_delete(style == "disabled");
        replay(ui, dir, run, 180)
    } else if suite == "tree-select" {
        let ui = select::TreeSelectDemo::new()?;
        ui.set_single(style == "1");
        ui.set_dark(dark);
        ui.set_small(small);
        ui.set_rtl(rtl);
        replay(ui, dir, run, 220)
    } else {
        let ui = tree::TreeDemo::new()?;
        ui.set_search(suite == "tree-search");
        ui.set_dark(dark);
        ui.set_small(small);
        ui.set_rtl(rtl);
        ui.set_appearance(match style.as_str() {
            "subtle" => tree::TreeAppearance::Subtle,
            "subtle-alpha" => tree::TreeAppearance::SubtleAlpha,
            "transparent" => tree::TreeAppearance::Transparent,
            _ => panic!("Unknown style"),
        });
        replay(ui, dir, run, 320)
    }
}
