use slint::{ComponentHandle, Model, ModelExt, ModelRc, VecModel};
use std::{cell::Cell, io::Write, rc::Rc, time::Instant};

slint::slint! {
    #[edition="1.19"]
    import { RVirtualDataGrid } from "../../base/virtual-grid.slint";
    import { TableRecord, TableValue } from "../../base/table.slint";
    export component GridBench inherits Window {
        title:"Rufluent selection benchmark";
        width:640px; height:400px;
        in property <[TableRecord]> records;
        in property <[int]> indices;
        in property <int> count;
        in property <bool> lazy;
        callback pick(string,bool);
        callback bulk(bool);
        public function jump(i:int){ grid.scroll-to(i); }
        out property <int> first:grid.first-visible;
        out property <int> rendered:grid.rendered-count;
        out property <bool> full:grid.all-selected;
        grid:=RVirtualDataGrid {
            width:root.width; height:root.height;
            select-row(id,v) => {root.pick(id,v);}
            select-all(v) => {root.bulk(v);}
            columns:["File","Owner","Status"]; rows:root.records;
            defer-selection-nodes:root.lazy; selection:multiple; selected-count:root.count; selected-indices:root.indices;
        }
    }
}

#[repr(C)]
#[derive(Default)]
struct Counters {
    size: u32,
    faults: u32,
    peak_ws: usize,
    ws: usize,
    pool: [usize; 4],
    pagefile: usize,
    peak_pagefile: usize,
    private: usize,
}
#[link(name = "kernel32")]
extern "system" {
    fn GetCurrentProcess() -> isize;
    fn K32GetProcessMemoryInfo(handle: isize, data: *mut Counters, size: u32) -> i32;
}
fn memory() -> Counters {
    let size = std::mem::size_of::<Counters>() as u32;
    let mut data = Counters {
        size,
        ..Default::default()
    };
    // The pseudo-handle refers to this probe. The OS fills the fixed-size structure.
    unsafe {
        assert_ne!(
            K32GetProcessMemoryInfo(GetCurrentProcess(), &mut data, size),
            0
        );
    }
    data
}
fn main() -> Result<(), Box<dyn std::error::Error>> {
    let args: Vec<_> = std::env::args().collect();
    let count = args[1].parse::<usize>()?;
    let selected = args[2].parse::<usize>()?;
    let mut log = std::fs::File::create(&args[3])?;
    writeln!(
        log,
        "frame,first,rendered,reads,microseconds,private,working_set,hash"
    )?;
    let ui = GridBench::new()?;
    ui.set_lazy(!args.iter().any(|arg| arg == "--eager"));
    ui.show()?;
    let reads = Rc::new(Cell::new(0usize));
    let read = reads.clone();
    let rows = ModelRc::new(count.map(move |index| {
        read.set(read.get() + 1);
        let name = format!("File {index}");
        let cells = [name.as_str(), "Mia", "Ready"].map(|s| TableValue {
            text: s.into(),
            ..Default::default()
        });
        TableRecord {
            id: name.into(),
            selected: (index as usize) < selected,
            cells: ModelRc::new(VecModel::from(Vec::from(cells))),
            ..Default::default()
        }
    }));
    if args.iter().any(|arg| arg == "--uia") {
        let source = Rc::new(VecModel::from(rows.iter().collect::<Vec<_>>()));
        let counter = reads.clone();
        ui.set_records(ModelRc::new(source.clone().map(move |row| {
            counter.set(counter.get() + 1);
            row
        })));
        ui.set_count(selected as i32);
        ui.set_indices(ModelRc::new(selected));
        let weak = ui.as_weak();
        ui.on_pick(move |id, value| update(&weak.unwrap(), Some(id.as_str()), value, false));
        let weak = ui.as_weak();
        ui.on_bulk(move |value| update(&weak.unwrap(), None, value, false));
        let path = std::path::Path::new(&args[3]).with_extension("cmd");
        let timer = slint::Timer::default();
        let weak = ui.as_weak();
        timer.start(
            slint::TimerMode::Repeated,
            std::time::Duration::from_millis(25),
            move || {
                if let Ok(cmd) = std::fs::read_to_string(&path) {
                    std::fs::remove_file(&path).unwrap();
                    let ui = weak.unwrap();
                    if cmd == "reads" {
                        let tmp = path.with_extension("tmp");
                        std::fs::write(&tmp, reads.get().to_string()).unwrap();
                        std::fs::rename(tmp, path.with_extension("reads")).unwrap();
                    } else if cmd == "disable" || cmd == "restore" {
                        let mut row = source.row_data(255).unwrap();
                        row.disabled = cmd == "disable";
                        row.selection_label = if row.disabled {
                            "Unavailable".into()
                        } else {
                            Default::default()
                        };
                        source.set_row_data(255, row);
                    } else if cmd == "sparse" {
                        let mut rows: Vec<_> = ui.get_records().iter().collect();
                        for (i, row) in rows.iter_mut().enumerate() {
                            row.selected = i % 2 == 0;
                        }
                        let indices: Vec<i32> = (0..rows.len() as i32).step_by(2).rev().collect();
                        ui.set_count(indices.len() as i32);
                        ui.set_indices(ModelRc::new(VecModel::from(indices)));
                        ui.set_records(ModelRc::new(VecModel::from(rows)));
                    } else if cmd == "reverse" {
                        update(&ui, None, false, true);
                    } else {
                        reads.set(0);
                        ui.invoke_jump(cmd.parse().unwrap());
                    }
                }
            },
        );
        ui.run()?;
        return Ok(());
    }
    let mut start_hash = None;
    for frame in 0..34 {
        let pos = match frame {
            0 | 33 => 0,
            1 => count - 1,
            _ => frame * 7919 % count,
        };
        reads.set(0);
        let start = Instant::now();
        if frame == 0 {
            ui.set_records(rows.clone());
            ui.set_count(selected as i32);
            ui.set_indices(ModelRc::new(selected));
        }
        ui.invoke_jump(pos as i32);
        let image = ui.window().take_snapshot()?;
        let elapsed = start.elapsed().as_micros();
        let mem = memory();
        let hash = image
            .as_bytes()
            .chunks_exact(640 * 4)
            .skip(35)
            .flatten()
            .fold(0u64, |h, b| h.wrapping_mul(31).wrapping_add(*b as u64));
        if frame == 0 {
            start_hash = Some(hash);
        }
        if frame == 33 {
            assert_eq!(start_hash, Some(hash));
        }
        let first = ui.get_first();
        assert_eq!(first, pos.min(count - 9) as i32);
        assert!(ui.get_rendered() <= 14);
        assert_eq!(ui.get_full(), selected == count);
        writeln!(
            log,
            "{frame},{first},{},{},{elapsed},{},{},{hash}",
            ui.get_rendered(),
            reads.get(),
            mem.private,
            mem.ws
        )?;
    }

    ui.hide()?;
    Ok(())
}

fn update(ui: &GridBench, id: Option<&str>, value: bool, reverse: bool) {
    let mut rows: Vec<_> = ui.get_records().iter().collect();
    if reverse {
        rows.reverse();
    } else {
        for row in &mut rows {
            if id.is_none_or(|key| key == row.id.as_str()) {
                row.selected = value;
            }
        }
    }
    let indices: Vec<_> = rows
        .iter()
        .enumerate()
        .filter_map(|(i, row)| row.selected.then_some(i as i32))
        .collect();
    ui.set_count(indices.len() as i32);
    ui.set_indices(ModelRc::new(VecModel::from(indices)));
    ui.set_records(ModelRc::new(VecModel::from(rows)));
}
