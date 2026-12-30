/// Layout used when deciding which avatars belong in the overflow list.
#[derive(Clone, Copy, Debug, Default, Eq, PartialEq)]
pub enum AvatarGroupLayout {
    #[default]
    Spread,
    Stack,
    Pie,
}

/// Borrowed slices in the original order. Pie includes the inline members in overflow.
#[derive(Debug, PartialEq, Eq)]
pub struct AvatarGroupPartition<'a, T> {
    pub inline_items: &'a [T],
    pub overflow_items: Option<&'a [T]>,
}

/// Partition like Fluent React 9.75.0. Spread and stack default to five slots.
/// Above the limit the last slot is reserved for the overflow trigger.
/// For compatibility, limits zero and one use JavaScript slice(1) and slice(0)
/// respectively on overflow. Use at least two slots for ordinary truncation.
pub fn partition_avatar_group_items<T>(
    items: &[T],
    layout: AvatarGroupLayout,
    max_inline_items: Option<usize>,
) -> AvatarGroupPartition<'_, T> {
    let (inline_items, overflow) = if layout == AvatarGroupLayout::Pie {
        (&items[..items.len().min(3)], items)
    } else {
        let limit = max_inline_items.unwrap_or(5);
        let split = match limit {
            n if items.len() <= n => 0,
            0 => 1,
            1 => 0,
            n => items.len() - (n - 1),
        };
        let (overflow, inline) = items.split_at(split);
        (inline, overflow)
    };
    AvatarGroupPartition {
        inline_items,
        overflow_items: (!overflow.is_empty()).then_some(overflow),
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn partition_matches_react() {
        let items = [1, 2, 3, 4, 5, 6];
        for layout in [AvatarGroupLayout::Spread, AvatarGroupLayout::Stack] {
            for (limit, start) in [
                (None, 2),
                (Some(0), 1),
                (Some(1), 0),
                (Some(2), 5),
                (Some(5), 2),
                (Some(6), 0),
                (Some(usize::MAX), 0),
            ] {
                let result = partition_avatar_group_items(&items, layout, limit);
                assert_eq!(result.inline_items, &items[start..]);
                assert_eq!(
                    result.overflow_items,
                    (start > 0).then_some(&items[..start])
                );
            }
        }
        for len in 0..=items.len() {
            let input = &items[..len];
            let result = partition_avatar_group_items(input, AvatarGroupLayout::Pie, Some(2));
            assert_eq!(result.inline_items, &input[..len.min(3)]);
            assert_eq!(result.overflow_items, (len > 0).then_some(input));
        }
    }
}
