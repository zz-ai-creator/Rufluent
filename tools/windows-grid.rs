// Included in accesskit_windows::node by windows-lcd.py.
// Logical positions follow the model, independent of RTL or the recycled slot.
fn rf_rows(grid: NodeRef<'_>) -> impl Iterator<Item = NodeRef<'_>> {
    grid.filtered_children(&filter)
        .filter(|n| n.role() == Role::Row)
}
// Virtual rows arrive as [viewport, earlier proxies, later proxies]. Rotate
// the first two runs in place, without allocating a second vector of NodeRefs.
fn rf_selection<'a, T>(grid: NodeRef<'a>, mut wrap: impl FnMut(NodeRef<'a>) -> T) -> Vec<T> {
    let selected = || rf_rows(grid).filter(|r| r.is_selected() == Some(true));
    if grid.class_name() != Some("RVirtualDataGrid") {
        return selected().map(wrap).collect();
    }
    let mut result = Vec::new();
    let mut first = None;
    let mut previous = None;
    let mut split = None;
    let mut end = 0;
    for row in selected() {
        let index = row.data().row_index();
        let start = *first.get_or_insert(index);
        if index < previous {
            if split.is_some() || index >= start {
                drop(result);
                return rf_sorted_selection(grid, wrap);
            }
            split = Some((result.len(), previous));
        }
        if let Some((_, last)) = split {
            if index < start {
                end = result.len() + 1;
            } else if index <= last {
                drop(result);
                return rf_sorted_selection(grid, wrap);
            }
        }
        previous = index;
        result.push(wrap(row));
    }
    if let Some((length, _)) = split {
        result[..end].rotate_left(length);
    }
    result
}

// Hosts can provide indices in arbitrary order.
fn rf_sorted_selection<'a, T>(grid: NodeRef<'a>, wrap: impl FnMut(NodeRef<'a>) -> T) -> Vec<T> {
    let mut rows = rf_rows(grid)
        .filter(|r| r.is_selected() == Some(true))
        .collect::<Vec<_>>();
    rows.sort_unstable_by_key(|row| row.data().row_index());
    rows.into_iter().map(wrap).collect()
}
fn rf_cells(row: NodeRef<'_>) -> impl Iterator<Item = NodeRef<'_>> {
    row.filtered_children(&filter).filter(|n| {
        matches!(
            n.role(),
            Role::Cell | Role::GridCell | Role::ColumnHeader | Role::RowHeader
        )
    })
}
fn rf_columns(grid: NodeRef<'_>) -> usize {
    rf_rows(grid)
        .next()
        .map(|r| rf_cells(r).count())
        .unwrap_or(0)
}
fn rf_count(grid: NodeRef<'_>) -> usize {
    grid.data()
        .row_count()
        .unwrap_or_else(|| rf_rows(grid).count())
}
fn rf_location(cell: NodeRef<'_>) -> Option<(NodeRef<'_>, usize, usize)> {
    if !matches!(
        cell.role(),
        Role::Cell | Role::GridCell | Role::ColumnHeader | Role::RowHeader
    ) {
        return None;
    }
    let row = cell.filtered_parent(&filter)?;
    let grid = row.filtered_parent(&filter)?;
    if row.role() != Role::Row || !matches!(grid.role(), Role::Table | Role::Grid) {
        return None;
    }
    let i = row
        .data()
        .row_index()
        .or_else(|| rf_rows(grid).position(|n| n.id() == row.id()))?;
    let j = rf_cells(row).position(|n| n.id() == cell.id())?;
    Some((grid, i, j))
}
fn rf_headers(grid: NodeRef<'_>, context: &Arc<Context>, column: Option<usize>) -> *mut SAFEARRAY {
    let mut items: Vec<IUnknown> = Vec::new();
    if let Some(header) = rf_rows(grid).next() {
        for (i, cell) in rf_cells(header).enumerate() {
            if cell.role() == Role::ColumnHeader && column.is_none_or(|c| c == i) {
                items.push(
                    context
                        .get_or_create_platform_node(cell.id())
                        .into_interface(),
                );
            }
        }
    }
    safe_array_from_com_slice(&items)
}
impl IGridProvider_Impl for PlatformNode_Impl {
    fn RowCount(&self) -> Result<i32> {
        self.resolve(|n| Ok(rf_count(n) as i32))
    }
    fn ColumnCount(&self) -> Result<i32> {
        self.resolve(|n| Ok(rf_columns(n) as i32))
    }
    fn GetItem(&self, row: i32, column: i32) -> Result<IRawElementProviderSimple> {
        self.resolve_with_context(|grid, context| {
            if row < 0
                || column < 0
                || row as usize >= rf_count(grid)
                || column as usize >= rf_columns(grid)
            {
                return Err(invalid_arg());
            }
            let (_, r) = rf_rows(grid)
                .enumerate()
                .find(|(i, n)| n.data().row_index().unwrap_or(*i) == row as usize)
                .ok_or_else(element_not_available)?;
            let cell = rf_cells(r)
                .nth(column as usize)
                .ok_or_else(element_not_available)?;
            Ok(context
                .get_or_create_platform_node(cell.id())
                .into_interface())
        })
    }
}
impl IGridItemProvider_Impl for PlatformNode_Impl {
    fn Row(&self) -> Result<i32> {
        self.resolve(|n| Ok(rf_location(n).ok_or_else(element_not_available)?.1 as i32))
    }
    fn Column(&self) -> Result<i32> {
        self.resolve(|n| Ok(rf_location(n).ok_or_else(element_not_available)?.2 as i32))
    }
    fn RowSpan(&self) -> Result<i32> {
        Ok(1)
    }
    fn ColumnSpan(&self) -> Result<i32> {
        Ok(1)
    }
    fn ContainingGrid(&self) -> Result<IRawElementProviderSimple> {
        self.resolve_with_context(|n, context| {
            let grid = rf_location(n).ok_or_else(element_not_available)?.0;
            Ok(context
                .get_or_create_platform_node(grid.id())
                .into_interface())
        })
    }
}
impl ITableProvider_Impl for PlatformNode_Impl {
    fn GetColumnHeaders(&self) -> Result<*mut SAFEARRAY> {
        self.resolve_with_context(|n, c| Ok(rf_headers(n, c, None)))
    }
    fn GetRowHeaders(&self) -> Result<*mut SAFEARRAY> {
        Ok(safe_array_from_com_slice(&[]))
    }
    fn RowOrColumnMajor(&self) -> Result<RowOrColumnMajor> {
        Ok(RowOrColumnMajor_RowMajor)
    }
}
impl ITableItemProvider_Impl for PlatformNode_Impl {
    fn GetColumnHeaderItems(&self) -> Result<*mut SAFEARRAY> {
        self.resolve_with_context(|n, c| {
            let (grid, _, j) = rf_location(n).ok_or_else(element_not_available)?;
            Ok(rf_headers(grid, c, Some(j)))
        })
    }
    fn GetRowHeaderItems(&self) -> Result<*mut SAFEARRAY> {
        Ok(safe_array_from_com_slice(&[]))
    }
}

// Route row operations through the same enabled controls as pointer input.
// Release the tree lock before dispatching actions that can update the model.
impl PlatformNode_Impl {
    fn rf_select_row(&self, selected: bool, exclusive: bool) -> Result<()> {
        let context = self.upgrade_context()?;
        let tree = context.read_tree();
        let node = self.node(&tree)?;
        let row = if node.role() == Role::GridCell {
            node.filtered_parent(&filter)
                .ok_or_else(element_not_available)?
        } else {
            node
        };
        let grid = row
            .filtered_parent(&filter)
            .ok_or_else(element_not_available)?;
        if grid.role() != Role::Grid || row.role() != Role::Row || row.is_selected().is_none() {
            return Err(invalid_operation());
        }
        if !grid.is_multiselectable() && !selected && row.is_selected() == Some(true) {
            return Err(invalid_operation());
        }
        // A virtual grid can replace its selection in one dispatch. Dispatching one click
        // per selected row would invalidate recycled item handles before the next click.
        if exclusive
            && selected
            && grid.is_multiselectable()
            && grid.class_name() == Some("RVirtualDataGrid")
            && grid.supports_action(Action::SetValue, &filter)
        {
            let index = row.data().row_index().ok_or_else(element_not_available)?;
            if index == 0 || index >= rf_count(grid) {
                return Err(invalid_operation());
            }
            if row.is_disabled()
                || rf_cells(row).next().is_some_and(|cell| {
                    cell.filtered_children(&filter)
                        .any(|n| n.role() == Role::CheckBox && n.is_disabled())
                })
            {
                return Err(element_not_enabled());
            }
            let (target_node, target_tree) = tree
                .state()
                .locate_node(grid.id())
                .ok_or_else(element_not_available)?;
            drop(tree);
            context.do_action(ActionRequest {
                action: Action::SetValue,
                target_node,
                target_tree,
                data: Some(ActionData::NumericValue(index as f64)),
            });
            return Ok(());
        }
        let mut requests = Vec::new();
        for candidate in rf_rows(grid) {
            let Some(current) = candidate.is_selected() else {
                continue;
            };
            if candidate.id() == row.id() {
                if current == selected {
                    continue;
                }
            } else if !current {
                continue;
            } else if !grid.is_multiselectable() {
                if selected && !exclusive {
                    return Err(invalid_operation());
                }
                continue;
            } else if !exclusive {
                continue;
            }
            let control = if candidate.author_id() == Some("rufluent:grid-offscreen") {
                candidate
            } else {
                let cell = rf_cells(candidate)
                    .next()
                    .ok_or_else(element_not_available)?;
                cell.filtered_children(&filter)
                    .find(|n| matches!(n.role(), Role::CheckBox | Role::RadioButton))
                    .ok_or_else(invalid_operation)?
            };
            if control.is_disabled() {
                return Err(element_not_enabled());
            }
            let (target_node, target_tree) = tree
                .state()
                .locate_node(control.id())
                .ok_or_else(element_not_available)?;
            requests.push(ActionRequest {
                action: Action::Click,
                target_node,
                target_tree,
                data: None,
            });
        }
        drop(tree);
        for request in requests {
            context.do_action(request)
        }
        Ok(())
    }
}
