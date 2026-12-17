#[path = "../host/text_layout.rs"]
mod text_layout;
use std::collections::HashMap;
use text_layout::{layout, Run};

fn parts(runs: &[Run]) -> String {
    runs.iter()
        .map(|r| {
            format!(
                "{{\"kind\":{},\"value\":\"{}\"}}",
                r.kind,
                r.value.replace('\\', "\\\\").replace('"', "\\\"")
            )
        })
        .collect::<Vec<_>>()
        .join(",")
}

fn main() {
    for row in std::io::stdin().lines() {
        let row = row.unwrap();
        let mut it = row.split('\t');
        let text = it.next().unwrap();
        let lang = it.next().unwrap();
        let mut next = || it.next().unwrap().parse::<f32>().unwrap();
        let (width, size, height, space) = (next(), next(), next(), next());
        let widths: HashMap<&str, f32> = it
            .map(|item| {
                let (word, value) = item.rsplit_once('=').unwrap();
                (word, value.parse().unwrap())
            })
            .collect();
        let result = layout(text, lang, width, size, height, space, |s| widths[s]);
        let boxes = result
            .boxes
            .iter()
            .map(|b| {
                format!(
                    "{{\"left\":{},\"top\":{},\"extent\":{}}}",
                    f64::from(b.left),
                    f64::from(b.top),
                    f64::from(b.extent)
                )
            })
            .collect::<Vec<_>>()
            .join(",");
        println!(
            "{{\"runs\":[{}],\"flow\":[{}],\"boxes\":[{}]}}",
            parts(&result.runs),
            parts(&result.flow),
            boxes
        );
    }
}
