//! Import RadioIndex and RadioOption alongside the window type.
use super::{RadioIndex, RadioOption};
use slint::{ModelRc, SharedString, VecModel};
use std::collections::HashMap;

pub struct RadioNavigation {
    positions: HashMap<SharedString, i32>,
    order: ModelRc<i32>,
    ranks: ModelRc<i32>,
}

impl RadioNavigation {
    pub fn build(rows: &[RadioOption]) -> Result<Self, &'static str> {
        let mut positions = HashMap::with_capacity(rows.len());
        let mut ranks = Vec::with_capacity(rows.len());
        let mut order = Vec::new();
        for (i, row) in rows.iter().enumerate() {
            let index = i32::try_from(i).map_err(|_| "Too many radio options")?;
            if positions.insert(row.value.clone(), index).is_some() {
                return Err("Duplicate radio value");
            }
            ranks.push(order.len() as i32);
            if !row.disabled {
                order.push(index);
            }
        }
        Ok(Self {
            positions,
            order: ModelRc::new(VecModel::from(order)),
            ranks: ModelRc::new(VecModel::from(ranks)),
        })
    }

    pub fn lookup(&self, value: SharedString, focus: SharedString) -> RadioIndex {
        RadioIndex {
            order: self.order.clone(),
            ranks: self.ranks.clone(),
            selected: self.positions.get(&value).copied().unwrap_or(-1),
            restored: self.positions.get(&focus).copied().unwrap_or(-1),
        }
    }
}
