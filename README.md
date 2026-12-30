# Rufluent

Follow the [design standard](docs/design.md) for styling, native behavior, events and component communication.

[简体中文](README.zh-CN.md)

Open **Typography** in the [Gallery](apps/gallery/src/App.rv) to compare all 17 named text presets with the default Text. The [standalone example](examples/typography/src/App.rv) shows how to use each preset in a Rust template.

Try [category navigation](examples/nav/src/Categories.rv) in **Tabs → Lists and options → Navigation**.

In the Gallery, open **Tabs → Lists and options → Color choices**.
Choose **Mix a color** to adjust [HSV sliders](examples/color-sliders/src/App.rv),
[opacity](examples/color-sliders/src/Alpha.rv) and the [two-axis color area](examples/color-sliders/src/Area.rv).
Select **Reset color** to restore the starting values.

Try [list selection](examples/lists/src/App.rv), [grouped options](examples/listboxes/src/App.rv),
a [Dropdown](examples/dropdowns/src/App.rv) or an [editable Combobox](examples/comboboxes/src/App.rv).
Compare [row swatches](examples/swatches/src/App.rv) with the
[controlled grid](examples/swatches/src/Grid.rv). Arrow keys move focus.
Enter or Space requests a selection. In the [pattern picker](examples/swatches/src/Media.rv),
choose Bands to select a local image or Add pattern to invoke a separate action.
In the Gallery, choose **Add gold**, select Gold, then open **Related examples**
and follow **Back to routing** to return to the list. The [menu link example](examples/menus/src/Links.rv)
shows how to cancel navigation while still closing the menu.

For keyboard navigation, open **Tabs → Lists and options → Data grid**.
Use the [data grid example](examples/datagrids/src/App.rv) to move
between cells with arrow keys. Control+Home and Control+End jump
to the first header and last cell. In the Gallery, select a delivery
and press Enter on **Team** to sort while keeping it selected.
The [sorting example](examples/datagrids/src/SortFiles.rv) shows
how to accept or reject a request.

Explore [static tables](examples/tables/src/App.rv) at three densities, [sort the rows](examples/tables/src/Sort.rv), or resize [cells with media and descriptions](examples/tables/src/Layout.rv). Use **Tab** to reveal [row actions](examples/tables/src/Actions.rv) or try [checkbox and radio selection](examples/tables/src/Selection.rv).

Try the [tag picker](examples/tag-picker/src/App.rv) to choose reviewers and remove tags from the keyboard.

Try the [search box](examples/search/src/App.rv) with Enter, Escape and the clear button. Try [selecting and dismissing tags](examples/tags/src/App.rv). Use arrow keys to navigate [grouped toolbar commands](examples/toolbars/src/App.rv). Try [nested themes](examples/themes/src/App.rv) to switch a single region between Teams palettes, or resize [message bars](examples/messages/src/App.rv) to see actions move below the text. In the gallery, open **Report details** and choose **View notifications** to try both.

The [legacy inventory](docs/inventory.json) maps all 87 original export names. The [React catalog](docs/catalog.json) tracks public names separately. See the [test record](docs/parity.md) for the states and behavior covered by each comparison.

Rust components for Ruvue and Ruvis, tested against Fluent UI React v9. The [gallery](apps/gallery/src/App.rv) demonstrates text, buttons, editable input, badges, separators and a live line goal. Explore [compound buttons](examples/compound/src/App.rv), [icons](examples/icons/src/App.rv), [presence](examples/presence/src/App.rv), [links](examples/links/src/App.rv) and [sliders](examples/sliders/src/App.rv) in standalone examples. See the [badge](examples/badges/src/App.rv), [divider](examples/dividers/src/App.rv) and [progress](examples/progress/src/App.rv) examples for additional variants. The [typography](examples/typography/src/App.rv) and [button](examples/buttons/src/App.rv) examples preserve Fluent UI names and props while sharing implementations.

```html
<RTitle1>Account</RTitle1>
<RButton appearance="primary" size="small" @click="save()">Save</RButton>
<RInput label="Name" placeholder="Name" v-model="name"/>
```

Follow the [build instructions](docs/development.md) to prepare the workspace with adjacent local checkouts. See [comparison criteria](docs/parity.md) and the [previous TypeScript implementation](https://github.com/zz-ai-creator/Rufluent/tree/typescript).

[MITNC-1.0](LICENSE) · [Third-party notices](crates/rufluent/licenses)

Browse the [carousel example](examples/carousel/src/App.rv) with page tabs and previous and next controls.

Try the [guided tour](examples/teaching/src/Steps.rv), [adaptive commands](examples/overflow/src/App.rv) and [nested context providers](examples/providers/src/App.rv).

[Review pages](examples/providers/src/ReviewPages.rv) combines menu and teaching surfaces with page controls. [Keyed transitions](examples/providers/src/Presence.rv) demonstrates how to keep an exiting row mounted and handle its return. Use the [template index](docs/catalog.json) to find callers of each exported component and the [context comparison guide](docs/development.md#replaying-a-context-comparison) to reproduce the checks.
