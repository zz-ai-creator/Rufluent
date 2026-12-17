#[path = "../../host/text_layout.rs"]
mod text_layout;

use slint::{ComponentHandle, ModelRc, SharedString, VecModel};
use std::{env, fs::File, io::Write, path::PathBuf};

slint::slint! {
    #[edition = "1.19"]
    import { RBody1 } from "../../base/typography.slint";
    export { RTextMeasure } from "../../host/text-measure.slint";
    export struct Entry {
        text: string, column: float, lang: string,
        runs: [{kind:int,value:string}], flow: [{kind:int,value:string}],
        boxes: [{left:length,top:length,extent:length}]
    }
    export component Demo inherits Window {
        title: "Rufluent · Rust text check";
        width:996px; height:104px; background:#fff;
        in property <[Entry]> entries;
        in property <int> alignment;
        in property <length> inset;
        for entry[i] in root.entries: Rectangle {
            x:i*166px; y:0px; width:166px; height:104px;
            line := RBody1 {
                x:root.inset; y:0px; width:entry.column*1px; height:self.preferred-height;
                align: root.alignment == 0 ? start : root.alignment == 1 ? center : end;
                lang:entry.lang; text:entry.text;
                font-runs:entry.runs; font-flow:entry.flow; flow-boxes:entry.boxes;
            }
            Rectangle { x:162px; y:line.height; width:1px; height:1px; background:#000; }
        }
    }
}

fn runs(items: Vec<text_layout::Run>) -> ModelRc<(i32, SharedString)> {
    ModelRc::new(VecModel::from(
        items
            .into_iter()
            .map(|r| (r.kind, r.value.into()))
            .collect::<Vec<_>>(),
    ))
}

fn entry(probe: &RTextMeasure, text: &str, lang: &str, column: f32) -> Entry {
    probe.set_column(column);
    let m = text_layout::layout(
        text,
        lang,
        column,
        probe.get_sizepx(),
        probe.get_leading(),
        probe.get_space(),
        |word| {
            probe.set_word(word.into());
            probe.get_advance()
        },
    );
    Entry {
        text: text.into(),
        lang: lang.into(),
        column,
        runs: runs(m.runs),
        flow: runs(m.flow),
        // Anonymous Slint struct fields use alphabetical tuple order.
        boxes: ModelRc::new(VecModel::from(
            m.boxes
                .into_iter()
                .map(|b| (b.extent, b.left, b.top))
                .collect::<Vec<_>>(),
        )),
    }
}

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let dir = PathBuf::from(env::args_os().nth(1).expect("output directory"));
    let probe = RTextMeasure::new()?;
    probe.set_sizepx(14.);
    probe.set_weight(400);
    probe.set_leading(20.);
    let ui = Demo::new()?;
    ui.show()?;
    for (group, inset, last, labels) in [
        (
            "",
            0.,
            150.,
            [
                "Design 设计 2026",
                "東京 Tokyo 42",
                "Studio 東京 Design lead",
                "Design 设计团队 2026",
            ],
        ),
        (
            "-edges",
            28.,
            130.,
            [
                "Design-system 设计",
                "  Studio   東京  ",
                "Workspace 设计",
                "File-name  東京 42",
            ],
        ),
        (
            "-latin",
            28.,
            130.,
            [
                "Workspace",
                "International team",
                "Design-system UI",
                "  Save   project  ",
            ],
        ),
        (
            "-punct",
            28.,
            130.,
            [
                "東京、京都。",
                "設計（東京）",
                "北京，上海。",
                "東京「京都」 UI",
            ],
        ),
    ] {
        ui.set_inset(inset);
        for (align, name) in ["left", "center", "right"].into_iter().enumerate() {
            ui.set_alignment(align as i32);
            let mut file = File::create(dir.join(format!("{name}{group}.rgba")))?;
            for lang in ["zh-CN", "ja-JP", "ko-KR", "en-US"] {
                for text in labels {
                    let rows =
                        [54., 68., 80., 96., 110., last].map(|w| entry(&probe, text, lang, w));
                    ui.set_entries(ModelRc::new(VecModel::from(rows.to_vec())));
                    let shot = ui.window().take_snapshot()?;
                    assert_eq!((shot.width(), shot.height()), (996, 104));
                    file.write_all(shot.as_bytes())?;
                }
            }
        }
    }
    ui.hide()?;
    Ok(())
}
