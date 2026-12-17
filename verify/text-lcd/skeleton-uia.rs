use slint::ComponentHandle;

slint::slint! {
    #[edition="1.19"]
    import { RSkeleton, RSkeletonItem } from "../../base/skeleton.slint";
    import { RSpinner } from "../../base/spinner.slint";
    import { RProgressBar } from "../../base/progress.slint";
    import { RFluentButton } from "../../base/fluent-buttons.slint";
    export component LoadingProbe inherits Window {
        title: "Rufluent Skeleton UIA";
        width: 360px; height: 280px;
        private property <int> step;
        private property <bool> loading: mod(step, 2) == 0;
        RSkeleton {
            x: 20px; y: 20px; width: 240px; height: 24px;
            label: "Initial"; busy: root.loading;
            RSkeletonItem { width: 240px; running: false; }
        }
        RSkeleton { x: 20px; y: 60px; width: 240px; height: 24px; label: "Default"; }
        RProgressBar {
            x: 20px; y: 100px; width: 240px; label: "Upload";
            maximum: [100,100,0,1,80,50,2][root.step];
            value: [25,25,-1,0,130,0,0.5][root.step];
            indeterminate: root.step == 1 || root.step == 3;
            immediate: true; running: false;
            field-description: "Status Details"; description: "Extra";
        }
        if root.step != 5: RSpinner {
            x: 20px; y: 204px; width: 260px; height: 56px;
            delay: root.step == 0 || root.step == 4 ? 30000ms : 0ms;
            label: root.step == 2 ? "" : "Loading";
            spinner-visible: root.step != 3;
            aria-label: "Fallback"; description: "Please wait";
            running: false;
        }
        RFluentButton {
            x: 20px; y: 150px; label: "Toggle";
            activate => { root.step = mod(root.step + 1,7); }
        }
    }
}

fn main() -> Result<(), slint::PlatformError> {
    assert_eq!(
        std::env::var("RUFLUENT_BACKGROUND_TEST").as_deref(),
        Ok("1")
    );
    LoadingProbe::new()?.run()
}
