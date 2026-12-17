# Images and avatars

[简体中文](images.zh-CN.md)

The [standalone consumer](../examples/images/src/App.ruvue) needs a Ruvue build with native `img` support. Its fixture package and application each own an asset called `@assets/bands.png`. The two tiles must differ even though both call the same public component.

```vue
<script setup lang="ts">
import { RImage, RAvatar } from "rufluent"
</script>
<template>
  <div>
    <RImage src="@assets/bands.png" alt="Bands" :width="48" :height="48" fit="contain" bordered/>
    <RAvatar name="Ada Lovelace" image="@assets/bands.png" :size="48"/>
  </div>
</template>
```

`RImage` accepts numeric pixel dimensions, `alt`, `block`, `bordered`, `shadow` and a square (default), rounded or circular shape. The default fit uses the renderer's image sizing. Cover crops and contain preserves the entire image. Center and none use intrinsic pixels, anchored at the center and top left respectively. Non-default fits without dimensions request both axes of the parent.

`RAvatar.image` is the string source for the React image slot. Until a successful load it retains the existing initials or person icon. Both components emit parameterless `load` and `error`. Browser event objects and complete React slot overrides remain outside this implementation.

## Reproduction

Run from the repository root with the reference dependencies installed.

```sh
python tools/image_fixtures.py
(cd tools/reference && node images.cjs)
python tools/image_origins.py <cli> <ruvis-path>
python tools/image_local.py <cli> <ruvis-path> quickjs
python tools/image_local.py <cli> <ruvis-path> v8
python tools/images.py <cli> <ruvis-path> quickjs
python tools/images.py <cli> <ruvis-path> v8
```

[Chrome evidence](../catalog/images-react.json) covers four states in two themes and two scale factors. Each capture requires five identical frames. Native checks require initial load, changed pixels, failed decode with AL visible, recovery and exact comparison of seven regions. The malformed PNG is intentional. Chrome uses the same bytes as data URLs so package resolution must be tested separately in the native consumer.

## Measured results

The [initial run](../catalog/images-initial.json) emitted seven errors per engine because forwarded paths were resolved in the component package. With caller-owned direct prop bindings, [both packages](../catalog/image-origins.json) resolve their own bands. The local test stages byte-identical component files with the fixture assets in one package under the build directory. It checks the decoder and component lifecycle independently of forwarding.

[QuickJS](../catalog/images-quickjs.json) and [V8](../catalog/images-v8.json) matched each other across all 16 states. Each engine matched all 80 interior color pairs. Each theme and scale emitted seven initial loads, two replacement loads, two decode errors and two recovery loads. These results do not establish full visual parity. Every state retains a nonzero pixel difference. For example, at 1x the first cover tile differs in six columns across the band boundary (288 pixels). At (37,40) Chrome gives RGB (255,185,0) and native gives (255,187,0). The shadow and broken-image alternative rendering also differ. The seven box comparisons exclude surrounding shadows and controls. Both comparison commands exit nonzero until the exact checks pass.

The [role scenario](../examples/images/roles.json) requires all seven accessible names with role Image before the first capture.

This fixture runs through the Ruvue CLI. The manifest provides package resolution only. A standalone Cargo desktop host also needs a matching Ruvue runtime and build dependency, an application build script calling `ruvue_build::compile()`, and a kit with `package.links` plus a build script calling `ruvue_build::export()` for its transitive imports.
