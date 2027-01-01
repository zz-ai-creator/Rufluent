# 开发指南

## 组件修改与定向构建

```sh
python -B tools/dev.py -p rufluent-buttons -p rufluent-badges
```

从 Rufluent 根目录启动。首次构建列出的示例。继续使用同一列表时，工具核对依赖固定版本、通过 Cargo 取得当前 CLI，并按编译器记录的输入选择需要重新准备的示例。只有组件库变动且无示例受影响时，只构建库。无变动时跳过示例构建。清理产物、更换目标目录、工具链或编译参数后，请加 `--all-targets` 让 Cargo 检查并构建全部指定示例。

单个无状态组件仅修改内联 Rust 取值函数体时，编译器会核对模板、样式、脚本声明和组件身份。只有两份宿主都能唯一定位旧工厂时才替换符号，保留 RVUI 和静态生成结果。出现歧义、状态、事件或依赖变化时重新生成。日志中的 `rebound` 表示使用了这条路径，`prepared` 列出实际执行准备的包。

本地调试时，`tools/dev.py` 使用动态及静态宿主引用的工厂并集。生成的 `target/ruvue/selected.rs` 仅用于这次定向构建。常规 Cargo、CI 及发布构建保留完整工厂。需要检查未选组件时，按下节执行完整准备和构建。

准备步骤共享工作区写锁。更换 CLI、修改清单、增删文件或记录失效后重新准备所选集合。复合组件仍会检查依赖关系。局部生成会撤销全量准备凭据，验收或重新使用 `--affected` 前需完整执行 `tools/prepare.py`。

### 依赖核验与组件失效

每次执行 `tools/dev.py` 时，并行核对锁定的 Cargo 依赖图和固定源码。两项检查都通过后才构建 CLI。日志中的 `verify_ms`、`compiler_ms`、`prepare_ms`、`build_ms` 分别记录核验、编译器就绪、生成和应用构建耗时。

仅当组件库没有其他 Ruvue 组件库依赖且只需准备该库时，工具通过内部参数 `--library-input` 传递本轮 Cargo 解析结果。调用方负责核验包身份和依赖图，CLI 复核清单路径、内容、版本与锁文件。不要手工构造或跨轮复用输入。其他情况使用标准 Cargo 解析。

组合组件仅在本地依赖完整、源码摘要和文件清单一致时复用。外部脚本和跨库引用会重新编译。含重定向路径的源码树请使用完整准备。

### 复用开发宿主

Buttons 和 Badges 已接入可选的 `dev-host` 特性。仍使用上面的命令，保持示例列表与顺序一致。首次生成时将桌面宿主编入 `rufluent-dev-host`，示例入口负责绑定定长工厂表。CLI 输出的 `stable_hosts` 记录所选特性。修改取值函数体后，Cargo 可以直接使用已有宿主。组件实现、示例入口和最终链接仍可能执行。切换示例集合或更改宿主契约可能重新编译整个开发宿主库。

其他示例保留原构建路径。接入时可参考 `examples/buttons/Cargo.toml` 和 `src/main.rs` 的特性开关，使用普通构建及定向构建分别核验。生成格式不匹配时工具回退到标准入口。普通 Cargo、CI、发布构建不需要开发宿主的生成文件。不要在全局设置 `RUFLUENT_DEV_HOST`。

## 日常构建与源码调试

请把三个独立检出目录并排命名为 `Ruvis`、`Ruvue`、`Rufluent`。相对路径指向同组工作树。先在 Ruvue 根目录执行 `cargo ui-dev`，再回 Rufluent 检查固定版本、准备并构建所需示例。

```sh
python -B tools/ruvis_pin.py --upstream ../Ruvis
python -B tools/prepare.py ../Ruvue/target/debug/ruvue.exe
cargo ui-dev -p rufluent-buttons -p rufluent-badges
cargo ui-debug -p rufluent-buttons
```

非 Windows 平台省略 .exe。若指定了目标目录，请使用实际 CLI 路径。日常产物在 debug，完整调试符号在 dev-debug。两者使用相同的开发视图。CLI、依赖锁、构建配置或清单变更后，需要全量准备。运行中断后不能复用上轮准备记录。此入口不替代发布与验收。

## Ruvis 验收基线

`Cargo.toml` 的 `[workspace.metadata.rufluent]` 记录 Ruvue、Ruvis 两个固定提交及 Ruvis 源码清单的 SHA-256。工作区和生成宿主统一从 `../Ruvue/vendor/ruvis` 加载渲染器。从相邻的 Ruvue 目录构建 CLI，生成宿主会使用编译 CLI 时的源码路径。采集脚本保留 `git` 作为默认渲染器参数，并清除 `RUVIS_PATH`。显式路径只接受 `../Ruvue/vendor/ruvis/crates/ruvis`。

运行 `python -B tools/ruvis_pin.py --upstream ../Ruvis`，用锁定的 Cargo 依赖图、清单和两个仓库的 Git 对象核对源码。加 `--host <app.exe>` 可检查生成宿主的独立依赖图和锁文件。Windows 上保留可执行文件旁的 `icudtl.dat`。依赖图本身无法证明旧二进制的来源。

本地调试宿主可在上述命令中加 `--links`。请一并保留原始 `hosts/<id>/app.exe` 和 `ruvis/cargo/debug` 构建目录。工具将可执行文件与 Cargo 产物逐一核对，沿编译指纹找到实际选中的库，再用可执行文件的依赖记录核对各库源码路径并输出哈希。构建记录已清理或无法唯一匹配时会报错。该检查不会重编任何示例。

同步依赖时可同时核对两个仓库的本地 `main` 和多个宿主，命令只读取构建记录与锁定的依赖图。

```sh
python -B tools/ruvis_pin.py --upstream ../Ruvis --local-main --links --host <official-app.exe> --host <consumer-app.exe>
```

Rust 预览宿主可能用自己的 `ruvue_api.rs` 导出 `ruvue` 接口。该目标沿用宿主包版本 `0.0.0`，可能显示 `matchesCli=false`。请核对 `generatedApi` 的源码摘要以及实际链接的 `ruvue-runtime`、`ruvue-view`、`ruvue-web` 和 `ruvis`。

Rufluent 负责控件样式、布局和调用逻辑。编译和宿主问题在 Ruvue 处理，原生布局和绘制问题在 Ruvis 处理。维护者在对应仓库的主线上实现并验证，保留其他并行改动。记录触发条件、基线、最小样例、原始差异和阈值，以及修复提交和解决项或保留理由、证据与影响范围。依赖更新按 Ruvis → Ruvue → Rufluent 传递。同步清单和锁文件，核对直接依赖、传递依赖与生成宿主使用同一提交。

单纯更新依赖只核对来源，不触发回归。收到明确修复后，按入口合并受影响场景，保持原阈值并回传结果。方向布局可用 `python -B tools/visual_recheck.py --manifest <清单> --sha256 <摘要>` 成组复算同基线记录，默认 `renderer` 填 `git`。新样式优先复用匹配的示例宿主，无需每次构建 Gallery。三方完成后再做整体回归。

首次使用新基线时在独立缓存中重新生成宿主。样式迭代可先用小型示例，正式批量准备前不要混用旧消费端。`visual_matrix.py` 和 `menu_matrix.py` 以完整提交隔离缓存并保存宿主、锁文件、实际源码及轨迹的校验记录。复算只接受当前基线的配套记录。其他采集脚本也必须提供同等来源证明方可计入验收。旧版本、混版和来源不明的产物仅归档，不再执行或计入验收。

将 Rufluent、Ruvue、Ruvis 放在同级目录，从 Ruvue 本地 main 构建 CLI。更新版本时先同步 Ruvue 的内置 Ruvis，再更新 Rufluent 的版本记录和 `Cargo.lock`。首次检出以及脚本、组件接口或模板变更后，先生成库入口，再生成使用方代码。下列 Windows 示例需要 Python 3.11 以上版本和支持 Rust 2024 的工具链。其他系统请去掉可执行文件后缀。

分发含有 Chromium 缺图图标的二进制程序时，请在随附材料中完整保留生成目录 `target/ruvue/LICENSE-Chromium.txt` 的版权声明、许可条件与免责声明。分发图标源码副本时也请保留这些内容。Rufluent 仍使用 MITNC-1.0 许可。

```sh
python tools/design_audit.py
python tools/text_presets.py --check
python tools/prepare.py ../Ruvue/target/debug/ruvue.exe
cargo run --locked -p rufluent-gallery
cargo run --locked -p rufluent-lists
cargo run --locked -p rufluent-listboxes
cargo run --locked -p rufluent-dropdowns
cargo run --locked -p rufluent-comboboxes
cargo run --locked -p rufluent-swatches
cargo run --locked -p rufluent-events
cargo run --locked -p rufluent-pilot
cargo run --locked -p rufluent-typography
cargo run --locked -p rufluent-buttons
cargo run --locked -p rufluent-badges
cargo run --locked -p rufluent-dividers
cargo run --locked -p rufluent-progress
cargo run --locked -p rufluent-images
cargo run --locked -p rufluent-avatars
cargo run --locked -p rufluent-personas
cargo run --locked -p rufluent-fields
cargo run --locked -p rufluent-checkboxes
cargo run --locked -p rufluent-radios
cargo run --locked -p rufluent-switches
cargo run --locked -p rufluent-drawers
cargo run --locked -p rufluent-messages
cargo run --locked -p rufluent-themes
cargo run --locked -p rufluent-tables
cargo run --locked -p rufluent-toolbars
cargo run --locked -p rufluent-tags
cargo run --locked -p rufluent-search
cargo run --locked -p rufluent-selects
cargo run --locked -p rufluent-spins
cargo run --locked -p rufluent-toggles
cargo run --locked -p rufluent-inputs
cargo run --locked -p rufluent-textareas
cargo run --locked -p rufluent-labels
cargo test --workspace --locked
cargo clippy --workspace --all-targets --locked -- -D warnings
```

已完整生成过工作区，且只修改了组件库中的 `.rv` 或 `.css` 文件时，可在 prepare 命令后追加 `--affected crates/rufluent/src/RTagPicker.rv crates/rufluent/src/RTagPickerControl.rv`，列出全部改动文件。工具先生成组件库，再按模板引用关系生成直接和间接使用者，同时修复缺失或引用失效工厂的入口，最后重新检查全部消费包的工厂引用。该检查只验证生成的引用。若改动涉及使用方源码、依赖、编译器、渲染器或动态引用，或不确定影响范围，请运行不带此选项的全量命令。

## 分工与成组复验

Rufluent 按 React 参考核对样式、布局与状态变化，并检查控件是否在正确时机调用标准接口、传入正确参数、处理返回结果。通用的事件派发、取消、绑定和输入法桥接由 Ruvue 统一验证。原生绘制、输入和无障碍映射由 Ruvis 验证。遇到基础能力差异，向对应项目提供最小复现、版本、预期和实测值，保留未决记录。收到修复版本后，只在 Rufluent 成组复验受影响的入口和相邻控件。底层单测通过后仍需确认控件集成结果。

对话框和弹出层每个 Rust 入口用一次矩阵采集所有主题与倍率。沿用原变体参数，用 `--recheck <run>` 整组复算。

```sh
python -B tools/dialogs.py <cli> git <dialogs-web>
python -B tools/dialogs.py <cli> git <dialogs-web> --recheck <dialogs-run>
python -B tools/popovers.py <cli> git <popovers-web> --recheck <pinned-popovers-run>
```

## 成组复核已有记录

同一帧内的控件共用原图。下方第一条命令用一套原生采集和四套浏览器参考，集中复算 Gallery 控件、侧栏和间隙。追加 `--verify-only <批次目录>` 只校验输入和报告的哈希，不重新计算像素。独立示例可将多份清单一起传给 `gallery_pixels.py --pairs`，同一对原图的所有区域放在同一条记录中。

```sh
python -B tools/gallery_batch.py <原生> <控件> <分组> <面板> <侧栏>
python -B tools/parity_batch.py <清单.json>
python -B tools/combobox_batch.py <CLI> <Ruvis> --interleave <常规> <组合> --ime <按键> <明细> <替换> <替换明细>
```

固定基准清单用 `cli` 记录 CLI 的 SHA-256，用 `revision` 记录渲染器提交。将 `main`、`spin`、`ime`、`events`、`motion` 和 `tags` 放入 `groups`。各组提供相对清单的 `index` 和 `report` 文件路径，并在 `sha256` 中填写报告摘要。标签组用 `records.json` 作索引。可追加 `--only motion tags` 选取子集。路径数和差异断言数分开记录。证据失效的组列入 `invalid`，从 `validTotals` 中排除。

### 成组复核独立示例的旧记录

可以在一份清单中列出多份示例的原始采集目录，无需运行旧版 CLI。归档时记录每份原件的 SHA-256。目录使用绝对路径或相对清单的路径。将下列占位内容替换成实际摘要。

```json
{
  "groups": {
    "inputs/light-and-dark": {
      "folder": "inputs-run",
      "capture": "<capture.json 的 SHA-256>",
      "report": "<report.json 的 SHA-256>",
      "pairs": "<pairs.json 的 SHA-256>"
    }
  }
}
```

```sh
python -B tools/visual_archive.py <清单.json>
python -B tools/visual_archive.py <清单.json> --pixels
```

第一条命令核对原报告、宿主标识、步骤、轨迹、截图及每张浏览器图的五次稳定采样。没有截图的组也要保存内容为空数组的 `pairs.json`。第二条命令还会复算有效图片对和各自的控件区域。工具先逐项核对参考，浏览器和原生两端的文件内容都相同时才共用差分图。倍率、采样点、阈值和各自的判定仍独立。

新报告保存在 `target/rust/archive-*` 下。证据无效时优先返回 2，其他有效组继续复核。原记录有差异或像素超限时返回 1，全部通过时返回 0。存档中的路径与摘要用于确认旧记录，当前构建需另行验证。

### 用组件原有规则成组计分

要重新检查各组件的事件、语义、几何与像素断言，可把使用同一 CLI 和渲染器路径的原始矩阵放在同一条命令里。每项使用采集时的浏览器参考目录和原生输出目录。浏览器图片的原始路径可从原生目录的 `pairs.json` 查到。

```sh
python -B tools/visual_recheck.py <CLI> <Ruvis> --jobs 2 --recheck images <图片参考> <图片记录> --recheck sliders <滑块参考> <滑块记录>
python -B tools/visual_recheck.py --help
```

跨 CLI 版本或工作区时，可以一次读取多份复核清单。只要证据有效，输出目录就会在 `groups.json` 旁生成可重复使用的 `replay.json`，包括存在已知差异的批次。

```sh
python -I -B tools/visual_recheck.py --manifest <第一批>/replay.json --manifest <第二批>/replay.json --jobs 2
```

清单内的相对路径从该清单所在目录解析。顶层 `groups` 对象按组名记录 `suite`、`cli`、`renderer`、`cwd`（原工作区根目录）、`reference` 和 `native`，以及原生目录中 `capture`、`report`、`pairs` 三个 JSON 文件的 SHA-256。若需验证清单本身，按清单顺序逐一传入 `--sha256`。评分脚本只取自当前工具目录，原工作区只提供所需示例或测试数据。同一基目录下完全相同的输入只评分一次，重复项保留名称并以 `reusedFrom` 标明来源。后续可用合并后的 `replay.json` 复核，或用 `archive.json` 生成共用像素页。

新采集的列表框记录可用 `listboxes` 和 `listboxes_controlled` 两个名称加入上述批次。对于没有 `capture.json` 的旧记录，可一次复核默认和受控两种用法。

```sh
python -B tools/listbox_batch.py --recheck default <默认参考> <默认记录> --recheck controlled <受控参考> <受控记录>
```

工具按原规则重算步骤、几何和图像，在 `target/rust/listbox-review-*` 标明缺少采集回执的组。可用 `--pins <索引> <SHA256>` 校验独立索引覆盖的文件，索引包含 `root` 和 `sha256`。与旧报告相同只能说明留存文件能复现原评分。证据有效时还会生成可用于像素对比页的 `pairs.json`。

再次核对整批时，用上次输出的清单路径和 SHA-256 执行下面的命令。清单固定的是复核时的文件。每条记录仍检查步骤、无障碍状态和几何。同一批里两张图的哈希、倍率和裁剪坐标都相同时，像素差只计算一次。

```sh
python -B tools/listbox_batch.py --replay <replay.json> <sha256>
```

标签选择器使用 `tag_picker`，传入第一组浏览器参考目录。工具从 `report.json` 和 `pairs.json` 还原原始场景顺序及其余参考路径。单场景记录和带 `--include` 的同页记录可以一起复核。

每个 `--recheck` 接受一组名称、参考目录和原生目录。重复项只执行一次。默认同时运行两组，可用 `--jobs` 选择 1 到 4 组。脚本只读取 CLI 文件校验摘要，不编译、不启动渲染器或浏览器。需要源码或操作脚本的组仍会检查这些输入。各组沿用原评分程序，核对重新计算的报告和区域清单。保留原始差异时返回 1，任一组证据缺失或结果不一致时返回 2，其余组继续运行。所有组都通过时返回 0。结果保存在新建的 `target/rust/visual-review-*/groups.json`。清单只记录渲染器路径，不能证明当前渲染器版本已通过这些场景。

所有输入都能核实时，输出目录还会生成 `archive.json`，保存原始报告、采集清单和图像配对表的本次摘要。即使存在已知差异，也可以用下方命令生成共用的像素对比页。任一组证据无效时不生成这份清单。

```sh
python -B tools/visual_archive.py <本次输出目录>/archive.json --pixels
```

### 头像、个人信息卡与加载环

以下命令在每个示例入口一次提交浅色、深色与 1×、2×。个人信息卡的默认、徽章、从右向左及照片各有独立入口，参考目录须与参数匹配。加载环可把标准时刻和中间时刻的 16 个场景合在一次调用中。每个场景的时钟独立，另测一次延迟显示入口。

~~~sh
python -B tools/avatars.py <CLI> <Ruvis> <头像参考>
python -B tools/personas.py <CLI> <Ruvis> <个人信息卡参考> [--badges | --rtl | --photos]
python -B tools/spinners.py <CLI> <Ruvis> <标准时刻参考> --with-intermediate <中间时刻参考>
~~~

在同一命令后加 `--recheck <采集目录>` 离线核对场景、截图摘要、轨迹及原报告。报告和差分图另存于 `target/rust`。退出码 0 表示通过，1 表示仍有超限，2 表示校验或执行失败。

### 组合框与微调框专项

组合框两套检查可单独或合并运行。每个模板共用一次原生矩阵，各场景组保留独立报告。原命令追加 `--recheck <批次目录>` 即可整批离线复算。复核会核对原宿主的场景数、各组汇总和完整报告。证据缺失或不一致时返回 2，问题列入 `incomplete`，其他独立组继续复核。两个独立按键边沿诊断会跳过平台默认动作，与完整按键检查分列。旧结果仅说明采集时的版本。输入变更后应重新采集相关组，并保留旧结果用于对照。

一次复核旧组合框批次中的 3 组详细事件。传入该批次使用的两份浏览器事件参考即可。审计分别列出原生约定和 Chrome 的严格差异。退出码 0 表示原生约定通过，1 表示原生约定有差异，2 表示证据无效。

```sh
python -B tools/composition_audit.py --batch <组合框批次> <按键明细> <替换明细>
```

要测试监听器阻止默认行为，在仓库根目录运行 `node tools/reference/composition_prevent.cjs`，将输出的参考目录传入下方命令。组合框四档、单行输入框与文本域浅色 1× 共用一个原生宿主。追加 `--recheck <原采集目录>` 可离线复核全部 144 路。浏览器或原生任一项有差异时返回 1，证据无效返回 2，两项均通过才返回 0。

```sh
python -B tools/composition_prevent.py <CLI> <Ruvis> <参考目录>
```

微调框的以下 11 组检查最多使用 4 个原生宿主。按需组合四组选项。长按组的限值参考含两个松开时点，安全检查的参考另含上下界、按钮和子图标命中、松开及移出。第一行输出整批目录。

```sh
python -B tools/spin_batch.py <CLI> <Ruvis> --edit <普通> <格式> <小数> --empty <按键> <编辑> <指针> --hold <计时> <指针时钟> <限值参考> --safety <上下界参考>
```

原命令追加 `--recheck <批次目录>`，即可校验输入并复算整批轨迹，无需重新编译。各组分别保存严格报告。追加 `--spin-ax <适配器>` 时，Rust 示例只运行一次，统一复核所有数值。兼容投影独立记录，严格结果保持原样。退出码 0 表示严格通过，1 表示有差异，2 表示证据无效。

微调框长按的浅暗主题和双倍率共用一个宿主。添加 `--with-limit` 后，两个松开时点也在同一矩阵内验证。长按报告写入 `report.json`，限值报告写入 `spin_limit.json`。追加 `--recheck <批次目录>` 可整组离线复算。

定位微调框调用差异时，以下命令把四档长按、两次先松开和三次先移出合为九路。它沿用原动作与断言，增加只读的请求历史采样。在 `calls.json` 中按零起始序号检查 `Limit` 与 `Rejected` 的参数、顺序及松开前后的变化。先松开和先移出另外比较边界之前、当下和等待之后的历史。追加 `--recheck <批次目录>` 可离线复核整组。退出码 1 表示仍有差异或停止后继续请求，2 表示输入或记录校验失败。宿主路径相同不代表底层版本相同，保留采集时的版本和源码记录。

~~~sh
python -B tools/spin_calls.py <CLI> <Ruvis> <计时参考> <指针参考> <限值参考> <移出参考>
~~~

```sh
python -B tools/spin_hold.py <CLI> <Ruvis> <计时参考> <指针参考> --with-limit <限值参考>
python -B tools/spin_hold.py <CLI> <Ruvis> <计时参考> <指针参考> --nested <spin_nested.cjs 输出目录>
python -B tools/partial_raster.py --group <参考> <原生> <诊断一> --group <参考> <原生> <诊断二>
```

栅格化对照会按参考和原生目录合并，同一帧只解码一次原图并计算一次原始区域指标。可以继续追加其他目录组合。结果按传入顺序编号。普通模式存在超限时返回 1，即使诊断模式通过也保留原差异。证据失效时返回 2。

批量报告按原报告的格式回读所有区域。任一帧记录了外扩 4 CSS px 区域时，所有档位都必须提供完整扩区，预算只含视口内的像素。每项的 `referenceChange` 直接比较常规 Chrome 与诊断图。`failedRegionGroups` 将常规超限项分为原生对两份图均超限、两份浏览器图互比也超限、仅常规与原生互比超限三组，按此顺序归类。分组只描述观测，不能替代归因或复验。

## 检查独立 Rust 示例

生成工作区代码并在 `tools/reference` 安装锁定的参考依赖后，从工作区根目录执行以下命令。

```sh
python -B tools/example_windows.py ../Ruvue/target/debug/ruvue.exe git
```

脚本从各示例包的清单读取主入口和测试场景。对于其他独立窗口，脚本间隔 32 毫秒读取两次元素树，检查标识和几何数据。运行计划、逐项记录、日志、`cases.json` 和 `coverage.csv` 保存在输出所示的 `target/rust` 子目录。模板覆盖率只统计通过检查的示例直接引用了哪些组件。条件分支可能仍处于隐藏状态，交互与渲染效果还需按下文进行浏览器对照。

另行运行补充交互脚本。除主入口外，对于每个独立窗口 `src/Name.rv`，此模式执行同一包根目录下的 `Name.json`。例如 `examples/providers/Form.json` 对应 `examples/providers/src/Form.rv`。此报告只统计有同名脚本的窗口，已计入启动检查的窗口不重复累加。

```sh
python -B tools/example_windows.py ../Ruvue/target/debug/ruvue.exe git --additional-scenarios
```

同一窗口可以有多个独立场景。以 `Triggers.rv` 为例，`Triggers.json` 检查键盘与指针激活，`TriggersDisabled.json` 在初始状态下直接点击五个禁用按钮，并核对点击位置。补充脚本在工具的 `SUPPLEMENTAL` 表中登记。`cases.json` 使用计划中的 `caseId` 分开记录各次结果。只有该窗口所有场景都通过，才将其计入一次模板覆盖。

## 组件

保留 Fluent 的组件名和语义，统一添加 R 前缀。例如 `<RTitle1>概览</RTitle1>` 和 `<RBody1>详情</RBody1>` 将内容传给同一个文字渲染实现。修改[共享实现](../crates/rufluent/src/typography/RText.rv)与[入口生成器](../tools/text_presets.py)后，运行不带 `--check` 的生成命令。按钮统一通过 RButton 的 `appearance`、`size`、`shape` 和 `disabled` 属性配置。

## 浏览器对照

安装 Chrome，在 tools/reference 下执行 `npm ci`，再运行 `node typography.cjs`、`node buttons.cjs` 或 `node capture.cjs`。各自会输出参考图目录。在工作区根目录运行 tools 下对应的 typography.py、buttons.py 或 pilot.py，依次传入 CLI 路径、../Ruvue/vendor/ruvis/crates/ruvis 和参考图绝对目录。需安装 Pillow 12.1 或更高版本。所有场景逐项应用[验收标准](parity.md)。

输入框矩阵使用 `node inputs.cjs` 和 `python tools/inputs.py`，参数与上述对照相同。浏览器分开记录 DOM input、React onChange 和 DOM change。

单独核对可见的事件记录时，在 tools/reference 运行 `node inputs.cjs --history`，再从仓库根目录运行 `python -B tools/inputs.py <cli> <ruvis> <参考目录> --history`。多行编辑器在两条命令后都加 `--textarea`。只要参考数据包含实测记录框，脚本就检查该区域。任一 RGB 通道差值超过 8 的像素占比不得超过 1%。初始空记录不设区域。报告同时给出两侧非灰色像素数量。使用 `--history` 时缺少实测参考会报错。追加 `--recheck <原始原生运行目录>` 可在动作和工具标识匹配时复用原生采集，渲染器仅校验路径，需另记版本。

RInput 和 RSpinButton 使用 `:input-tab-index="order"`，RTextarea 使用
`:textarea-tab-index="order"`。属性作用于内部编辑器。设为 0 时按正常顺序参与 Tab 导航，
设为 -1 时跳过，但仍可直接聚焦。省略时沿用原生行为，禁用时不会加入 Tab 顺序。

在仓库根目录运行 `node tools/reference/editor_tabs.cjs`，再运行
`python tools/editor_tabs.py <cli> <renderer> <reference>`。四档共用一个宿主。
编辑器焦点测试和输入框像素矩阵都可加 `--recheck <capture>` 离线复核。
多行输入框的 `--textarea` 放在最后。

安装参考依赖后运行 `python tools/catalog.py --check`。[清单](catalog.json)覆盖大写开头的导出，含上下文提供者与工具，排除 DATA 常量。路径仅表示存在同名公开入口，null 表示尚无对应入口。去掉 `--check` 可刷新清单。

### 按组件名查 Rust 接口

[接口索引](contracts.json)以 `components.RDropdown` 等公开名称为键。查 `rustImport` 得到导入语句，查 `inputs` 得到值类型与必填标记，查 `slots`、`models` 和 `events` 得到插槽、模型和组件通知。事件的 `arguments` 保留 Rust 处理器参数顺序，`eventObjectIndex` 从零开始。比如 `RNavItem.click` 的第一个参数是 `PointerEvent`，`RDropdown.optionSelect` 的两个参数是 `String` 和 `Vec<String>`。透传到根元素的普通 DOM 事件不在组件通知列表内。

常用组件另有 `usage`，包含公开主题令牌、尺寸、组合、焦点、无障碍、键盘操作和示例路径。示例路径相对仓库根目录。要在应用中使用下拉框，可直接查阅 `components.RDropdown.usage.example`。其他组件可从清单的 `templateReferences` 查找引用。

运行 `python -B tools/component_contracts.py ../Ruvue/target/debug/ruvue.exe --check`，使用当前 CLI 导出的接口核对索引。修改[使用说明](../tools/component_usage.json)或公开接口后，先刷新清单，再去掉 `--check` 重新生成接口索引。命令调用 `ruvue exports`，无需启动窗口。

### RLabel

`node labels.cjs` -> `python tools/typography.py <cli> <ruvis> <reference> --labels`

### Rust 同步事件

遵循[组件设计规范](design.zh-CN.md)。[事件示例](../examples/events/src/App.rv)中，两个编辑器均透传 `@beforeinput`、`@input` 的 `InputEvent` 和提交时 `@change` 的 `Event`。使用 `event.target().value` 读取编辑值，组件根为当前监听目标。模型请求使用 `@update:modelValue`。测试覆盖取消、传播、受控拒绝、禁用点击、再次聚焦但未编辑。

先在 tools/reference 目录运行 `node events.cjs`，再执行以下命令。

```sh
python tools/gallery.py ../Ruvue/target/debug/ruvue.exe git --matrix
python tools/events.py ../Ruvue/target/debug/ruvue.exe ../Ruvue/vendor/ruvis/crates/ruvis
python tools/event_parity.py <events-web-directory> <events-native-directory>
```

### 批量比对像素

安装 Pillow 后，在仓库根目录任选下列命令。每次运行都会在 `target/rust` 下创建新目录并打印路径。打开 `index.html`，可以按名称筛选，并排查看截图，叠加差异像素。页面直接引用原始 PNG，请保留原图。自动化流程可读取 `report.json` 或 `frames.csv`。

```sh
python -B tools/gallery_pixels.py --desktop <previous-gallery> <current-gallery>
python -B tools/gallery_pixels.py --match <browser-directory> <native-directory>
python -B tools/gallery_pixels.py --pairs <manifest.json>
```

对视口相同、显式指定整数倍率的浏览器对照批次，运行 `python -B tools/gallery_tiles.py <gallery-pixels目录> --tile 10`。选择布局对齐的场景，滚动时同一格可能对应不同控件。工具核对两侧图像哈希，按 CSS 坐标分格，每帧每个通道最大差值超过 8 的物理像素只计一次。每格按倍率展示超差点最多的样本，依次为浏览器、Rust 和放大四倍的差分。离线诊断沿用原验收门槛。

运行 `python -B tools/gallery_hotspots.py <解压后的图集目录>` 可直接复核重复差异。
工具按 `SHA256SUMS` 核对帧表和区域表，校验入选图像哈希，并复算局部 RGB 差异。
页面收录所有超限区域，以及任一通道差超过 8 的像素占比达到 0.5% 的区域。
筛选不改变 1% 的验收门槛。仅同组同名区域中两侧尺寸与 RGB 完全一致的记录共用预览。
请保留解压目录以便页面引用原图。纯色点沿用已记录的结果，完整验收仍需运行原测试。

对留存的浏览器清单，先执行 `python -B tools/gallery_regions.py <manifest.json> <new.json>`，
再运行 `python -B tools/gallery_pixels.py --pairs <new.json>`。保留原始文件路径。
未标注帧需提供指向五次相同截图哈希的 `state`，并同时提供以 `dark-1-`、`dark-2-`
或对应浅色前缀命名的两档截图。工具从哈希所在的对象及其子项读取 CSS 像素矩形，
接受 `x, y, width, height` 字段或同顺序的四个数值组成的 `bounds` 数组。
仅用于采用该坐标约定的采集器。空框和视口外框分别计数，保留已有区域和纯色采样点。
在查看器中选择区域后可跳到含同名区域的前后帧。路径中的序号代表记录位置，
列表重新排序时还应核对标签。

- `--desktop` 读取两次 `gallery.py --matrix` 生成的清单，核对 PNG 哈希。任一像素的 RGB 不同都会标记该帧。
- `--match` 按两个目录顶层的 PNG 文件名配对，忽略 `*.diff.png`。浏览器目录下的 `frames/attempts.jsonl` 须有连续五次截图记录，且哈希均与参考图一致。
- `--pairs` 接受 JSON 数组，例如 `[{"id":"light-1/open","web":"target/rust/web/open.png","native":"target/rust/native/open.png"}]`。相对路径以当前工作目录为准。可用 `attempts` 指定其他截图日志，或用 `state` 指向五个哈希组成的数组，例如 `"target/rust/web/light-1.json#/states/0/hashes"`。

浏览器对照中，任一 RGB 通道差值大于 8 的像素超过整图 1% 时，该帧会被标记。整图排名用于排查差异。小控件即使整图通过，仍须逐项核对[验收标准](parity.md)中的几何、局部区域、平色和交互。退出码 0 表示没有标记，1 表示存在超限帧，2 表示输入无效，包括缺图、尺寸不一致或采样不稳定。

同一组控件尽量共用画面。按主题、倍率和动效设置批量运行，在每个采样状态保留一张原生截图和对应的节点记录。以浏览器实测的 CSS 坐标给同一图像对添加多个 `regions`，复核时只需重跑 `--pairs`。每个区域用唯一名称和 `[x, y, 宽, 高]` 描述，`scale` 为截图倍率，默认为 1。工具先生成整图差值，再从中读取各个区域，四边外扩 4 个 CSS 像素并裁到视口内。可选的 `probes` 填写视口内的平色采样点。

```json
[{
  "id": "light-2/toolbar",
  "web": "target/rust/web/toolbar.png",
  "native": "target/rust/native/toolbar.png",
  "scale": 2,
  "regions": [
    {"name": "Save", "box": [16, 12, 80, 32], "probes": [[24, 20]]},
    {"name": "Cancel", "box": [104, 12, 80, 32]}
  ]
}]
```

在查看器中选择区域即可放大同一对原图，`regions.csv` 包含逐区域数据。整图或任一区域超限、平色点通道差值大于 1 均返回 1。重叠区域分别判断，整图像素只计算一次。可运行 `python -B tools/gallery_pixels_test.py` 在不构建 Rust 的情况下核对这一规则。

每组按钮先在 `tools/reference` 运行 Chrome 命令，再从仓库根目录运行对应原生命令。可选的 `--status` 在 FluentProvider 内记录可见的激活历史。省略它可复现原来的按钮基准。每个示例把两种主题与两档倍率合为一组截图。拆分按钮另验名称与回退标签。在原生命令后追加 `--recheck <运行目录>` 可复用已有矩阵、节点树和语义记录。用 `python -B tools/gallery_pixels.py --pairs <文件> ...` 合并四份 `pairs.json`，检查整帧、事件文字及各按钮。启用 `--status` 后，整帧和事件文字分别允许最多 1% 的像素在任一 RGB 通道相差超过 8。按钮纯色采样保留原有的一级差值上限。

```text
node split_buttons.cjs --status
python -B tools/compound.py <cli> <ruvis> <split_buttons-web> --split
node button_icons.cjs --status
python -B tools/compound.py <cli> <ruvis> <button_icons-web> --icons
node compound.cjs --status
python -B tools/compound.py <cli> <ruvis> <compound-web>
node menu_buttons.cjs --status
python -B tools/compound.py <cli> <ruvis> <menu_buttons-web> --menu
```

在 `tools/reference` 依次运行 `node spins.cjs --status`、`node spins.cjs --status --ax`、`node selects.cjs --status`、`node links.cjs --status`。微调框的视觉与无障碍参考必须使用同一模式。每个示例在一次宿主调用里运行浅色、深色与两种倍率。复用每帧原图检查控件、状态文字和整图，分别统计任一 RGB 通道差值大于 8 的像素，超过 1% 记为超限。

以下命令可追加 `--recheck <原生运行目录>`，直接按已保存的操作、轨迹和截图复核。将三份 `pairs.json` 一起传给 `python -B tools/gallery_pixels.py --pairs` 即可批量检查局部。编辑和空值专项 `spin_edit.py`、`spin_empty.py` 也支持同样的离线复核，后者还会核对 `Empty.rv` 源文件哈希。

```text
python -B tools/spins.py <cli> <ruvis> <spins-web> <spins-ax>
python -B tools/selects.py <cli> <ruvis> <selects-web>
python -B tools/links.py <cli> <ruvis> <links-web>
```

下列命令将原位松开和先移出再松开的五个计时场景合并到一个宿主。追加 `--recheck <原生运行目录>` 可直接核对原始步骤与轨迹。单独运行时省略 `--with-leave` 及其路径，或用移出参考配合 `--leave-first`。合并运行中移出场景带 `leave-` 前缀。

长按 600 毫秒后原位松开，React 9.75.0 在指针移出前又请求了六次上限值，Rufluent 在匹配的指针松开时停表。因此松开和移出两次历史记录均有差异，严格命令保留退出码 1。此处比较的是请求次数，数值包装不影响结果。

```text
python -B tools/spin_limit.py <cli> <ruvis> <spin-limit-web> --with-leave <spin-leave-web>
```

在 `tools/reference` 运行 `node checkboxes.cjs --status` 和 `node radios.cjs --status`。每个原生示例一次跑完两种主题和两档倍率，每帧共用一张图检查控件、边框采样点和可见事件记录。记录文字须一致，文字区域与整帧分别允许最多 1% 的像素在任一 RGB 通道相差超过 8。省略 `--status` 可复现原控件基准。在下列任一命令末尾追加 `--recheck <运行目录>` 可复用轨迹和 PNG，无需编译。将生成的 `pairs.json` 传给 `tools/gallery_pixels.py --pairs` 可复查局部区域。

```text
python -B tools/checkboxes.py <cli> <ruvis> <checkboxes-web>
python -B tools/checkboxes.py <cli> <ruvis> <radios-web> --radio
```

在 `tools/reference` 运行 `node switches.cjs --fluent` 可同时验证九个开关、Reverse 按钮和事件文字。把输出目录传给下方的 `tools/switches.py`。两端都在按钮中心按下、释放，再移到页面边缘。浏览器在点击冒泡时暂停开关过渡，随后按 0、50、100、150、200 毫秒采样。八档共用一次原生矩阵，120 张截图各检查整图、九个开关和两个辅助区。每个区域外扩 4 CSS 像素，边差上限为 1 CSS 像素，纯色采样的通道差上限为 1。每个区域和整图中通道差超过 8 的像素均不得超过 1%。不带参数的浏览器脚本保留仅含开关的旧基准，不检查辅助区域。

在 `tools/reference` 运行 `node images.cjs --fluent` 和 `node sliders.cjs --fluent`，把两个采集目录分别传给下方对应的 Python 命令。[辅助按钮检查](helper-buttons.md)包含键盘、指针和事件日志对照。

开关、滑块和图片的 `tools/switches.py`、`tools/sliders.py`、`tools/images.py` 默认各调用一次 `--matrix`，一次运行收齐所有主题、倍率和适用的动效设置。每个截图步骤之前读取节点树。用各自首次运行打印的目录替换下方的 `<…-run>`。可用输出中的 `pairs.json` 合并多组区域报告。

```sh
python -B tools/switches.py <cli> <ruvis> <switches-web>
python -B tools/switches.py <cli> <ruvis> <switches-web> --recheck <switches-run>
python -B tools/menus.py <cli> <ruvis> <nested-menus-web> --nested
python -B tools/menus.py <cli> <ruvis> <nested-menus-web> --nested --recheck <nested-run>
python -B tools/menu_matrix_test.py
python -B tools/gallery_pixels.py --pairs <switches-run>/pairs.json <sliders-run>/pairs.json <images-run>/pairs.json
```

菜单、菜单动效和键盘搜索按 Rust 入口分组，每个入口启动一次矩阵。嵌套菜单另用一个宿主测试独立触发器。保留采集目录原位置，复验时沿用原变体参数并传入首次打印的目录，即可复用原图、操作脚本和事件记录。菜单名称来自触发器，截图区域仍沿用浏览器原标签。

每组菜单采集会在结果目录内保存一份辅助脚本原件。可从另一份工作区复核，前提是辅助脚本内容逐字节一致。较早的记录仍须保留原路径上的辅助脚本。

`--recheck` 校验操作、CLI 哈希、渲染器路径、矩阵轨迹及 PNG 哈希，使用原文件复算断言，输出另存，不启动 CLI。它复核的是采集当时的结果。修改组件、宿主或渲染器后，先重新生成受影响的原生截图。

### Gallery 上下文

在 `tools/reference` 运行 `node context-providers.cjs`，记下输出目录。完成组件库和 Gallery 的 prepare 后，在仓库根目录运行以下命令。

```sh
python -B tools/gallery_contexts.py ../Ruvue/target/debug/ruvue.exe ../Ruvue/vendor/ruvis/crates/ruvis <context-providers-web-directory>
```

在浅色、深色各 1 倍和 2 倍下，检查面包屑当前页，按 React 参考核对头像、骨架屏和面包屑尺寸。检查文件正序、倒序和恢复后的行数据、按钮及排序状态，再用键盘改变联系人必填设置，检查错误提示关联、清空和重新进入页面。截图保留在输出目录，脚本不做整页像素等价判定。

要单独检查联系人卡片外观，在 `tools/reference` 执行 `node gallery-contact.cjs`。用这个新参考与 `gallery_contexts.py` 的输出比较。脚本分别以两窗口内的卡片左上角为原点，检查七个矩形及其外扩 4 像素的区域。截图不缩放，另核对边框与底色，并保留每个状态的差图。

```sh
python -B tools/gallery_contact.py <gallery-contexts-directory> <gallery-contact-web-directory>
```

### 评审引导的键盘导航

在 `tools/reference` 运行 `node gallery-guide.cjs`，记下输出的参考目录。回到工作区根目录，先为组件库和 Gallery 执行 prepare，再在 `target/rust` 下选择一个未使用的输出目录。

```sh
python -B tools/gallery_guide.py prepare target/rust/guide <gallery-guide-web-directory>
ruvue test -p rufluent-gallery --matrix target/rust/guide/matrix.json --engine native --ruvis-path ../Ruvue/vendor/ruvis/crates/ruvis --json > target/rust/guide/trace.json
python -B tools/gallery_guide.py check target/rust/guide <gallery-guide-web-directory>
```

Gallery 直接聚焦触发按钮，React 用 Tab 到达同一按钮。接下来的 15 次按键检查选中状态、焦点、关闭和再次打开。比较时对齐两个弹层的原点，检查标题栏、标题图标、关闭按钮和页脚七个区域的相对位置和像素，每个区域向外扩 4 个 CSS 像素。脚本检查两个按钮的底色和页码文字，记录各区域的实际差异像素数，并将每个展开状态的页脚差图保存在 `diff/` 下。这组检查不覆盖触发按钮的绝对位置或 Gallery 整页。

复核旧记录时可复用主题、倍率、事件和截图。下面两条命令不启动浏览器或原生程序，输出写到新的 `target/rust` 子目录。第一条命令一次检查 Gallery 的浅色和暗色各 1×、2× 共四档。第二条命令把独立示例按 `--recheck 示例名 浏览器目录 原生目录` 分组，重复指定同一组只复核一次。示例名可用 `default`、`brand`、`navigation`、`count` 和 `guide`。证据损坏时会在 `groups.json` 内记录原因并继续复核其余组。退出码 2 表示证据无效，1 表示存在差异，0 表示通过。

```sh
python -B tools/gallery_guide.py recheck target/rust/guide <gallery-guide-web-directory>
python -B tools/teaching.py --recheck default <default-web> <default-native> --recheck brand <brand-web> <brand-native> --recheck guide <gallery-guide-web-directory> target/rust/guide
```

独立示例会按原操作、树和截图重新计分，并与原报告逐项核对。新记录还保存 `capture.json` 供逐文件校验。对缺少此清单的旧记录，`groups.json` 中的 `pinned` 为 `false`。此时复核可证明重算结果一致，无法证明采集时的二进制或每个文件的原始身份。

### Field 标签与编辑器上下文

在 `tools/reference` 运行 `node fields.cjs`，再从仓库根目录运行 `python -B tools/fields.py <cli> <ruvis> <参考目录>`。一次原生矩阵覆盖横排和竖排标签、两种主题和两种倍率。每种布局从初始截图提取字段、标签、编辑框外框、编辑区、校验信息和提示区域。后续步骤检查焦点、无障碍名称及描述、值和警报。两个示例均通过 Rotate 按钮切换到横排布局，像素报告还单独检查按钮所在区域。

追加 `--recheck <原生结果目录>` 可复用已保存的矩阵。运行 `python -B tools/gallery_pixels.py --pairs <原生结果目录>/pairs.json` 查看区域报告。

### 光标与绝对定位文字

从 `tools/reference` 运行 `node caret_order.cjs`，在仓库根目录将输出目录作为以下两条命令的参考目录。

```sh
python -B tools/caret_order.py inputs <cli> <ruvis> <参考目录>
python -B tools/caret_order.py textareas <cli> <ruvis> <参考目录>
```

每条命令从示例源码生成测试页，放在该包已忽略的 target 目录内，使用一个宿主运行四档。保持编辑器聚焦且选区折叠，在其后显示两段相同的输入记录，变换绘制顺序和间距。每档八个状态，每个状态一张图，按浏览器实测边界检查两段文字。两端有无非灰像素必须一致，各区域内 RGB 任一通道差超过 8 的像素占比最多 1%。报告单列非灰像素数。

Chrome 每帧按 `tools/reference/caret_outline.json` 核对前 12 个轮廓控件的边界及圆角半径。每张原图在 `pairs.json` 中另列 48 个 4 × 4 CSS 像素的圆角区域，以控件名和方位（TL、TR、BL、BR）标识。圆角诊断见画廊像素报告，1% 的文字判据只用于两段记录。

保留生成的测试页、采集目录及浏览器参考。追加 `--recheck <采集目录>` 可离线核对操作、记录、哈希及局部区域。将两份 `pairs.json` 一起传给 `tools/gallery_pixels.py --pairs` 可查看合并图像。

### 多行输入框

[RTextarea](../crates/rufluent/src/RTextarea.rv) 使用原生 textarea，并与 RInput 共用[编辑器样式](../crates/rufluent/src/editor.css)。通过 `textarea-id` 关联 RLabel。独立矩阵覆盖三种尺寸、轮廓和两种填充外观，以及可编辑、禁用、只读、错误状态。默认编辑器使用 `resize: none`，拖动右下角后尺寸保持不变。显式调整尺寸的模式和上游已弃用的阴影外观尚未验收。

在 tools/reference 运行 `node textarea_drag.cjs`，再从仓库根目录运行 `python -B tools/textarea_drag.py <cli> <ruvis> <参考目录>`，使用前一步输出的参考目录。四档各检查 36 个控件，无需额外截图。视觉矩阵还检查每个编辑器右下角内侧 8×8 CSS 像素区域，任一颜色通道的最大差值不得超过 8。

`RTextarea` 的 `resize` 支持 `none`（默认）、`horizontal`、`vertical` 和 `both`。调整作用在内部文本框上，外框的 flex 布局仍会限制宽度。运行 `node textarea_resize.cjs`（tools/reference 目录）后，在仓库根目录运行 `python -B tools/textarea_resize.py <cli> <ruvis> <参考目录>`。示例在 160px 宽的外框内向右下拖动 20×16px。四种模式同屏，拖动前后各一张图。各框允许 1px 几何偏差。外扩 4px 的区域和右下角 12×12px 区域分别要求 RGB 最大通道差超过 8 的像素占比不超过 1%。追加 `--recheck <原生结果目录>` 可离线复核。

在 tools/reference 运行 `node textarea_resize.cjs --flex`，将输出目录传给同一 Python 命令，即可验证最小宽度 200px 的自适应外框。测试从右向左拖动，检查横向增宽及相邻组件的位置变化。用 `python -B tools/gallery_pixels.py --pairs <固定结果>/pairs.json <自适应结果>/pairs.json` 可合并两组区域。

运行 `node textarea_resize.cjs --limits`，将输出目录传给同一 Python 命令。页面同时展示三种尺寸和四种调整模式，各主题和倍率记录六个状态，包含超过上限、反向拖动 16px 以及回到最小尺寸。小、中、大号对应的高度范围依次为 40–200px、52–260px、64–320px。每个状态的 12 个编辑框共用一张截图。

在 tools/reference 下运行 `node inputs.cjs --textarea`，然后回到仓库根目录执行以下命令。

```sh
python tools/inputs.py ../Ruvue/target/debug/ruvue.exe git <reference> --textarea
../Ruvue/target/debug/ruvue.exe test -p rufluent-events --engine native --ruvis-path ../Ruvue/vendor/ruvis/crates/ruvis --scenario examples/events/multiline.json
```

## 切换按钮

`RToggleButton` 复用 `RButton` 的模板与 CSS。用 `<RToggleButton :default-checked="true">Follow</RToggleButton>` 指定初始选中。点击监听器先收到当前的 `PointerEvent`，调用 `event.prevent_default()` 可以取消本次切换。传入 `:checked` 后，即使没有监听器也以父级值为准。使用 `@update:checked` 接受或拒绝新值，或用 `v-model:checked` 双向绑定。持续选中状态通过 `aria-pressed` 暴露。

在 `tools/reference` 运行 `node buttons.cjs --toggle`，再回到工作区根目录运行 `python -B tools/buttons.py <cli> git <reference-directory> --toggle`。15 帧逐帧核对 60 个逻辑框和选中状态，包括选中后描边变粗导致的布局变化。

核对自定义状态色时，在 `tools/reference` 运行 `node button_themes.cjs`，回到仓库根目录运行 `python -B tools/button_themes.py <cli> git <reference-directory>`。[按钮示例](../examples/themes/src/Buttons.rv) 为选中、悬停和按下分别指定不同颜色。两端文字与数字都分成两个子节点，保持行内测量条件相同。

在 `tools/reference` 运行 `node field_themes.cjs`，再在仓库根目录运行 `python -B tools/field_themes.py <cli> git <reference-directory>`。[表单示例](../examples/themes/src/Fields.rv) 改变 16 个令牌，依次悬停 8 个区域，切回默认主题再恢复自定义配色。

在 `tools/reference` 运行 `node menu_themes.cjs`，再在仓库根目录运行 `python -B tools/menu_themes.py <cli> git <reference-directory>`。[菜单示例](../examples/themes/src/Menus.rv) 对照菜单文字、图标、分隔线和开关。各状态采用不同令牌值，按下后在菜单外松开，避免改变选中项。

在 `tools/reference` 运行 `node command_themes.cjs`，再从仓库根目录运行 `python -B tools/command_themes.py <cli> git <参考目录>`。[命令示例](../examples/themes/src/Commands.rv) 对照链接、复合按钮与面包屑的键盘焦点、悬停、按下和主题还原。在目标上松开后再移出，避免浏览器拖选文字。

在 `tools/reference` 运行 `node elevation.cjs`，再在根目录运行 `python -B tools/elevation.py <cli> git <参考目录>`。[阴影示例](../examples/themes/src/Elevation.rv) 对照四档独立的阴影令牌、键盘焦点和默认主题还原。保留 `tools/cards.py --choice` 的原时序。另用 `python -B tools/cards.py --choice --separate-clicks <cli> git <卡片参考目录>` 对照 Playwright 的独立单击。该组在连续单击之间推进模拟时钟，报告与原组分开。

在 `tools/reference` 运行 `node status_themes.cjs`，保留输出的参考目录。在根目录运行 `python -B tools/status_themes.py <cli> git <参考目录>`。[状态示例](../examples/themes/src/Status.rv) 对照状态徽章、人员信息、评分、消息条及通知。父级文字色与局部覆盖的前景令牌取不同颜色，分别核对继承与显式用色。

在 `tools/reference` 运行 `node focus_tokens.cjs`，用输出目录在仓库根目录运行 `python -B tools/focus_tokens.py <cli> git <参考目录>`。[焦点示例](../examples/themes/src/FocusTokens.rv) 对照 React 计算样式核对 `--colorStrokeFocus2`，再通过 Tab 检查原生端恢复默认主题前后的焦点目标、颜色和几何。临时节点的编号变化单列。组件整体视觉仍须另行比对。

在 `tools/reference` 运行 `node surface_themes.cjs`，用输出目录在仓库根目录运行 `python -B tools/surface_themes.py <cli> git <参考目录>`。[面板示例](../examples/themes/src/Surfaces.rv) 从自定义配色切换到默认主题再切回，对照 React 计算色检查前景、填充、描边和模态遮罩，同时核对布局稳定性和恢复后的截图。圆角或相邻阴影可能改变实际像素。保留原始差异，核对 Chrome 同位置的像素后再判断是否属于令牌问题。

在 `tools/reference` 运行 `node foreground_themes.cjs`，用输出目录在仓库根目录运行 `python -B tools/foreground_themes.py <cli> git <参考目录>`。[前景色示例](../examples/themes/src/Foregrounds.rv) 给默认颜色相同的令牌设置不同值，覆盖导航、选项卡、标签、信息按钮、教学浮层标题和树项。分别核对树项行和展开图标的静止、悬停及按下状态。React 通过门户挂载教学浮层，标题内各插槽按标题局部坐标核对，弹出位置另验。

在 `tools/reference` 运行 `node nav_tokens.cjs`，用输出目录在仓库根目录运行 `python -B tools/nav_tokens.py <cli> git <参考目录>`。[导航示例](../examples/themes/src/NavTokens.rv) 从自定义颜色切到标准颜色再切回，分别核对分拆项两侧按下、静态项悬停、选中指示条和抽屉裁剪区，保留整窗评分。

在 `tools/reference` 运行 `node strokes.cjs`，用输出目录在仓库根目录运行 `python -B tools/strokes.py <cli> git <参考目录>`。[描边示例](../examples/themes/src/Strokes.rv) 核对滑块轨道、手柄、色区、带框图像、标签外框和左右两侧的分隔线。浏览器离线运行，未加载远程透明度纹理。平移后的手柄对照绘制框，其余插槽对照布局框。

### RBadge

使用 `<RBadge appearance="tint" color="success">Ready</RBadge>` 展示非交互状态。默认使用品牌色、中等尺寸、实心和圆形。[独立示例](../examples/badges/src/App.rv)覆盖 32 个外观与颜色组合、6 种尺寸与 3 种形状的组合，以及默认值。使用 `#icon` 插槽添加前置图标，设置 `icon-position="after"` 可后置。另有 16 个样本覆盖前后位置、仅图标及图文组合。系统强制颜色仍待验证。

在 `tools/reference` 执行 `node badge-css.cjs --check`，依据安装的 React 样式与主题令牌校验配色表。省略 `--check` 可重新生成。运行 `node badges.cjs` 后，在根目录执行 `python tools/badges.py <cli> <ruvis> <reference>`。徽章区域以外的差异独立统计，要求为零。

头像和徽章调色板使用 Fluent 原始令牌名，未指定主题的嵌套 Provider 继承外层令牌，缺少令牌时沿用网页默认色。在 `tools/reference` 依次运行 `node avatar-css.cjs --check`、`node badge-css.cjs --check` 和 `node identity_themes.cjs`，用最后一条命令输出的目录作为 `<reference>`，在仓库根目录运行 `python -B tools/identity_themes.py <cli> <ruvis> <reference>`。[主题示例](../examples/themes/src/Identity.rv) 从自定义色切到标准色再切回。

### RCounterBadge

使用 `<RCounterBadge :count="unread"/>` 显示整数计数。默认隐藏零值，设置 `show-zero` 后显示。超过 `overflow-count`（默认 99）时显示上限和加号。默认插槽内容优先于计数。使用 `dot` 显示 6px 圆点。外观、颜色、尺寸和形状复用 RBadge。

### RDivider

使用 `<RDivider align-content="start">Status</RDivider>` 创建带名称的水平分隔线。设置 `vertical` 改为垂直方向，设置 `inset` 在两端留出 12px。默认插槽提供可访问名称，无文字时省略名称引用。[独立示例](../examples/dividers/src/App.rv) 覆盖两个方向及 default、brand、subtle、strong 四种外观。

### RBreadcrumb / RBreadcrumbItem / RBreadcrumbDivider / RBreadcrumbButton

用 `RBreadcrumb` 的 `aria-label` 为导航区域命名。每个 `RBreadcrumbItem` 包裹一个 `RBreadcrumbButton`，项与项之间放置 `RBreadcrumbDivider`。当前页设置 `:current="true"`。当前页按钮可聚焦并阻止激活。设置原生 `:disabled="true"` 后 Tab 跳过该项。导航尺寸可设为 `small`、`medium`、`large`，子项继承。

[默认示例](../examples/breadcrumbs/src/App.rv) 使用 Tab 导航。[方向键示例](../examples/breadcrumbs/src/Arrows.rv) 设置 `focus-mode="arrow"`，支持左右循环、Home、End 和焦点记忆。提供非空 `href` 时渲染为[原生链接](../examples/breadcrumbs/src/Links.rv)，并转发原始点击事件。当前页链接和禁用链接会移除地址并退出 Tab 顺序。面包屑链接在松开空格时激活，取消该次 keyup 可以阻止点击。[混合示例](../examples/breadcrumbs/src/Mixed.rv) 同时使用链接、装饰图标和按钮。

在祖先元素设置 HTML `dir="rtl"`，分隔符和左右方向键跟随反转，Home 和 End 仍按文档顺序移动。参见[从右向左的键盘示例](../examples/breadcrumbs/src/ArrowsRtl.rv)。

### RSkeleton / RSkeletonItem

用 `<RSkeleton aria-label="正在加载个人资料">` 包裹一个或多个 `<RSkeletonItem/>`。组提供忙碌状态的进度条语义，不设置数值。单独使用的占位项仅作装饰。形状支持占满宽度的 `rectangle`、`square` 和 `circle`，尺寸用 `:size="40"` 指定，默认 16。每项可覆盖组设置。嵌套组继承动画和外观，重新指定形状和尺寸。[示例](../examples/skeletons/src/App.rv) 展示了 `wave` 和 `pulse` 两种动画及 `opaque` 和 `translucent` 两种外观。

### RSpinner

进度未知时可用 `<RSpinner label="保存中" :delay="250"/>` 延迟 250 毫秒显示。没有可见文字时，使用 `aria-label` 提供无障碍名称。[尺寸和位置示例](../examples/spinners/src/App.rv)展示从 `extra-tiny` 到 `huge` 的八档尺寸，默认 `medium` 为 32px。用 `label-position` 设置文字位置，支持 `before`、`after`（默认）、`above` 和 `below`。在品牌色或深色背景上可用 `appearance="inverted"`。减弱动态模式下旋转变慢，弧长固定。挂载和取消见[延迟示例](../examples/spinners/src/Delay.rv)。

### RProgressBar

使用 `<RProgressBar aria-label="Transfer" :value="completed" :max="total"/>` 表示确定进度，省略数值表示不确定进度。非正上限按 1 处理，数值限制在有效范围内。`color` 支持 brand、success、warning 和 error。使用 `thickness="large"` 显示 4px 轨道，使用 `shape="square"` 显示直角。不确定进度使用品牌色，常规模式滑动，减少动态效果时改为透明度脉冲。Gallery 示例通过多行编辑器的原生 input 事件更新行数进度。

### RImage

使用 `<RImage src="./bands.svg" alt="Palette" fit="contain" :width="48" :height="48"/>`。路径相对于调用方解析，用原生 `load` 和 `error` 事件观察资源变化。支持 default、center、none、cover 和 contain。未指定宽高且适配模式非默认时，图片使用容器尺寸。[独立示例](../examples/images/src/App.rv)另覆盖固有尺寸、边框、阴影、圆角、圆形及资源缺失后恢复。

### 按钮图标

`RButton`、`RToggleButton` 和 `RCompoundButton` 通过 `#icon` 接收装饰图标。默认在文字前显示，`icon-position="after"` 可将图标放在文字后。纯图标按钮必须有无障碍名称，建议使用 `aria-label`。普通按钮和切换按钮的图标随尺寸使用 20、20、24px，双行按钮使用 40px。SVG 采用 `1em` 大小和 `currentColor` 填充即可跟随按钮状态。[示例](../examples/button-icons/src/App.rv)演示三档尺寸和点击行为。

纯图标 `RButton` 的三档最大宽度分别为 24、32、40px。[45px 按钮示例](../examples/button-icons/src/Targets.rv)在调用方使用 `.page .actions > .target` 同时设置 `width`、`max-width` 和 `height`，保留了标准的 20px 图标。独立的 `RIcon` 默认占用 1em。要在 14px 正文中显示 21px 图标，请给 `RIcon` 传 `:font-size="21"`，让内部 SVG 填满这个盒子。

### RSplitButton

`<RSplitButton menu-label="Save options" :expanded="open" @primary-click="save" @menu-click="toggle">Save</RSplitButton>` 组合两个原生按钮。两个组件通知分别传递对应按钮的原始 `PointerEvent`。调用方管理展开状态和内容。省略 `menu-label` 时，菜单按钮通过 `aria-labelledby` 引用主按钮。用 `#icon` 提供主操作图标，`#menuIcon` 替换箭头。仅显示图标的主操作须提供 `aria-label`。详见[独立示例](../examples/split-buttons/src/App.rv)和[名称关联](../examples/split-buttons/src/Names.rv)。

### 菜单

`RMenu` 内的列表通过 `aria-labelledby` 引用触发器，独立列表使用自身的 `aria-label`。检查无障碍信息时，请同时指定名称和角色，区分菜单与同名按钮或父菜单项。

在 `RMenu` 的 `#trigger` 插槽内放入触发器文字，在默认插槽内放入带可访问名称的 `RMenuList`。`RMenu` 使用 `RMenuTrigger` 创建按钮，使用 `RMenuPopover` 作为锚定浮层内的面板。触发器插槽接收内容，避免嵌套按钮。用 `RMenuItem` 声明命令，`RMenuDivider` 添加装饰分隔线。方向键和首字符搜索都能聚焦禁用项。每次按键从下一项开始匹配标题，末尾回到开头。比如 Clone 的无障碍名称为 Duplicate 时，连续按 C 仍会在 Copy 和 Clone 之间循环。见[键盘示例](../examples/menus/src/Search.rv)。要添加[子菜单](../examples/menus/src/Nested.rv)，在列表中再放一个 `RMenu`，其触发器会以菜单项呈现。[菜单的展开方向](../examples/menus/src/PopupDirection.rv)由 `RFluentProvider` 决定，触发器单独设置的 `dir` 不改变展开方向。LTR 下主菜单与触发器左边缘对齐，按右方向键向右展开子菜单。RTL 下主菜单与触发器右边缘对齐，按左方向键向左展开子菜单。按相反的方向键或 Escape 返回上级菜单项。悬停延迟默认为 500 毫秒，指针从触发器进入子菜单时会取消延迟关闭。菜单项监听器接收原生点击事件。详见[独立示例](../examples/menus/src/App.rv)。

[菜单项插槽](../examples/menus/src/Details.rv)在普通项、复选项和单选项中共用布局。`#icon` 放 20px 图标，`#subText` 放第二行说明，`#secondaryContent` 放尾部提示。显示快捷键文字不会自动注册按键。在 `RMenu` 设置 `:has-icons="true"` 或 `:has-checkmarks="true"` 可为整列预留空间，`RMenuList` 可单独覆盖两项，包括显式传入 false。图标中的文字也参与无障碍命名。装饰文字应设 `aria-hidden="true"`，可用 `aria-label` 指定完整名称。

[RMenuSplitGroup](../examples/menus/src/Split.rv) 将两个 RMenuItem 排在同一行。
用 aria-label 为组命名。左右键在两项之间切换，到边界后不循环。
在首项继续按返回方向键，可以退出[嵌套子菜单](../examples/menus/src/SplitNested.rv)。
[两行命令示例](../examples/menus/src/SplitMultiline.rv)演示带副标题的首项。
第二项为[子菜单触发器](../examples/menus/src/TriggerPairColumn.rv)时，首项有副标题会让触发器垂直居中。只有标题换行时，两项仍等高。

如果是[两个普通命令](../examples/menus/src/SplitCaptionColumn.rv)，第二项带副标题时，第二项垂直居中。仅首项带副标题时，第二项撑满整行高度。第二项改为子菜单触发器后，触发器自己的副标题不影响对齐。

[链接组合示例](../examples/menus/src/SplitLinkColumn.rv)演示如何放入 `RMenuItemLink`。两个链接与两个命令一样，第二项使用紧凑宽度并显示分隔线。链接与命令混排时，两者都是同类元素中的第一项，平分可用宽度，不显示分隔线。

用 [RMenuGroup](../examples/menus/src/Groups.rv) 组织相关命令，首项放一个 `RMenuGroupHeader`。分组通过 `aria-labelledby` 引用标题文字。方向键会跳过标题并跨组移动。

[分组子菜单布局示例](../examples/menus/src/PopupGroup.rv) 省略标题，用于测量两个紧邻的命令。按提供方方向对应的键打开 Share，再按下、上方向键。焦点环跨过两行的交界处，文字保持原绘制顺序。请保留菜单行的默认层级。

要让[菜单保持展开](../examples/menus/src/Persist.rv)，在 RMenu 上设置
`:persist-on-item-click="true"`。普通命令、链接和单选项继承最近菜单的设置，默认关闭。
复选项和开关默认保持展开。单项可用 `:persist-on-click` 显式传入 `true` 或 `false` 覆盖默认行为。
[混合选项示例](../examples/menus/src/PersistChoices.rv)演示了如何在一次操作中既更新选择又关闭菜单。
在子菜单中激活选项时，其关闭策略也适用于已展开的祖先菜单。

[长子菜单](../examples/menus/src/PopupChild.rv)先尝试提供方文字方向对应的首选侧，再尝试另一侧。每侧依次尝试顶部对齐、居中和底部对齐，最后考虑在触发项上方居中显示。入场动画跟随实际选中的位置，展开和返回键仍由提供方的文字方向决定。

入场期间调整窗口大小时，子菜单会从自身的 dialog 读取新的实际位置，只更新两个方向的位移变量，保持动画名称不变。从侧面切换到上方时，淡入效果和动画进度会延续。菜单关闭时取消视口订阅。

主菜单先在触发按钮下方依次尝试对齐起始边和结束边，再按相同顺序尝试上方。起始边跟随提供者方向，LTR 为左边，RTL 为右边。触发按钮自身的局部方向不改变顺序。参见[窗口边角示例](../examples/menus/src/PopupCorners.rv)。

主菜单也订阅视口变化，在布局完成后从 dialog 读取实际选中的位置。上下翻转时，只改变纵向起始位移，保留动画进度。仅改变水平对齐边时，滑入方向保持不变。[调整窗口大小示例](../examples/menus/src/PopupResize.rv)覆盖普通动画和减弱动画。

使用 [RMenuItemCheckbox 和 RMenuItemRadio](../examples/menus/src/Choices.rv) 声明带名称的选项。每项传入 `name` 和 `value`。在 `RMenu` 上通过 `:default-checked-values` 指定初始选择，或通过 `:checked-values` [控制选择](../examples/menus/src/Controlled.rv)。两者都接收由组名和值组成的字符串对列表，受控空列表清空选择。监听 `@checked-value-change` 获取组名和该组请求的 `Vec<String>`，由父级决定是否接受。按默认设置，复选后菜单保持展开，单选后关闭，重复选择当前值也会触发点击。单项显式传入的 `:checked` 优先决定显示，原生点击仍会冒泡。

[RMenuSubTrigger](../examples/menus/src/SubTrigger.rv) 保留旧库的独立子菜单触发器入口，对应 Fluent 的 MenuTrigger 与 MenuItem 组合。`label` 提供可访问名称和缺省标题，默认插槽替换可见标题，`#submenuIndicator` 可替换箭头。点击未被取消时，通过 `v-model` 请求展开。未绑定时由触发器保存展开状态。独立触发器只负责发出请求，需要弹层、悬停计时和焦点管理时使用嵌套 `RMenu`。

[子菜单标题示例](../examples/menus/src/SubmenuLabelColumn.rv) 组合使用 `#icon`、`#content`、`#subText` 和 `#secondaryContent`。显式提供的 `#content` 优先于默认插槽标题。普通触发器沿用菜单项的规则，为 `#checkmark` 预留位置并隐藏勾选标记。

[嵌套菜单示例](../examples/menus/src/PopupTriggerDetails.rv) 用 `#trigger` 提供标题，默认插槽放弹层列表。两级触发器都接收 `#icon`。顶层按钮可用 `#menuIcon` 替换菜单图标。子菜单项还接收 `#checkmark`、`#subText`、`#secondaryContent` 和 `#submenuIndicator`。省略 `#submenuIndicator` 时，内置箭头随提供器方向翻转。

[RMenuItemSwitch](../examples/menus/src/Switches.rv) 与 RMenuItemCheckbox 共用按名称分组的选择逻辑和 `menuitemcheckbox` 角色。右侧开关属于菜单项，不单独占用 Tab 焦点。每项设置 `name` 和 `value`，可用 `#switchIndicator` 自定义指示器内容。[受控示例](../examples/menus/src/ControlledSwitches.rv) 展示父组件如何处理更新。[多行示例](../examples/menus/src/SwitchDetails.rv) 展示图标、副标题、快捷键和行尾开关的组合。

面板入场时淡入并移动 10 个 CSS 像素，正常时长 400 毫秒，减少动态模式下为 1 毫秒。动画方向按请求的下方或右侧位置确定，视口边缘自动翻转时的表现尚待验证。

### RMenuButton

设置 `:disabled-focusable="true"` 可让禁用按钮保留在 Tab 顺序中，优先于 `disabled`。
轮廓按钮展开时四边各占 3px。[展开按钮示例](../examples/menus/src/ExpandedButtons.rv)
展示两种文字方向下的换行和图标位置。

用 `<RMenuButton :expanded="open" @click="toggle">Actions</RMenuButton>` 创建受控触发按钮。父组件管理展开状态、内容和焦点。按钮透传原生点击事件，`aria-expanded` 默认为 false。`#icon` 提供前置图标，`#menuIcon` 替换尾部箭头。没有文字时须提供 `aria-label`，此时若传入前置图标就只显示该图标。详见[菜单按钮示例](../examples/menu-buttons/src/App.rv)。

### RCompoundButton

通过 `<RCompoundButton secondary-content="新建文件" @click="create">创建</RCompoundButton>` 显示两行文字。默认插槽覆盖 `label`，`#secondaryContent` 覆盖副标题。用 `#icon` 放置装饰图标，`icon-position="after"` 将其移至文字后方。默认无障碍名称合并两行文字，可用 `aria-label` 指定名称。以 `PointerEvent` 接收原生点击。普通禁用跳过 Tab，`:disabled-focusable="true"` 保留焦点并禁止激活。见[独立示例](../examples/compound/src/App.rv)。

### RIcon

通过 `RIcon` 的默认插槽传入一个使用 `currentColor` 且宽高为 `100%` 的 SVG。设置 `:font-size="24"` 和 `primary-fill="#0f6cbd"` 指定大小与颜色，省略时继承文字大小和颜色。非空 `title` 优先于 `aria-label`。无名称时图标作为装饰隐藏。交互操作由外层按钮或链接提供。见[示例](../examples/icons/src/App.rv)。此组件对照 `@fluentui/react-icons`，不计入 React 组件包的同名导出。

### RPresenceBadge

使用 `<RPresenceBadge status="away" size="medium" :out-of-office="true" aria-label="林悦外出"/>` 表示人员状态。默认状态为 `available`，默认尺寸为 16px。六档尺寸从 `tiny` 到 `extra-large`，直径依次为 6、10、12、16、20、28px。通过 `#icon` 替换装饰图形，图片名称由外层提供。省略 `aria-label` 时将根据状态生成英文名称。

内置路径来自 Microsoft 的 `@fluentui/react-icons` 2.0.344，沿用[原 MIT 许可](../crates/rufluent/licenses/fluent-icons.txt)。

### RAvatar

设置 `status="available"` 可在头像上叠加随尺寸调整的状态徽章。`badge` 插槽可以提供自定义内容。

使用 `<RAvatar name="Ada Lovelace" :size="40" color="colorful"/>`。通过 `image` 设置照片，`initials` 指定缩写，`id-for-color` 固定配色键。可见信息不足时，用 `aria-label` 提供无障碍名称。

### RPersona

使用 `<RPersona name="Ada Lovelace" secondary-text="Engineering"/>`。首行默认显示姓名，可用 `primary-text` 或 `primaryText` 插槽覆盖。第三行、第四行分别使用 `tertiary-text` 和 `quaternary-text`。文字默认排在头像之后，可设 `text-position="before"` 或 `"below"` 改到头像之前或下方。`text-alignment="center"` 使头像与文字组居中对齐。尺寸从 extra-small 到 huge 共六档，默认 medium。

使用 `presence-only status="available"` 将头像换为状态徽章。`avatar-label` 可覆盖头像或徽章的无障碍名称。用 `<RPersona name="Grace Hopper" status="away"/>` 在头像上叠加状态徽章。未显式提供标签时，图像名称包含状态。`secondaryText`、`tertiaryText`、`quaternaryText` 插槽优先于对应的文字属性。例如，`<template #secondaryText>Engineering</template>` 可直接添加第二行。

用 `image` 传入本地照片。`#badgeIcon` 可替换图标并保留徽章及其状态。[照片示例](../examples/personas/src/Photos.rv) 使用正方形 viewBox 的 SVG，CSS 宽高均为 100%。默认徽章位于右下角，父级设置 `dir="rtl"` 时位于左下角，照片本身保持原方向。

### RField

用 `<RField label="Alias" hint="Letters only" :required="true" :validation-message="message">` 包裹一个 RInput 或 RTextarea。编辑器自动关联标签和描述，校验消息排在提示之前。编辑器显式指定的 `:required="false"` 优先。使用 `orientation="horizontal"` 将标签放在控件旁边。直接在编辑器上绑定 v-model 和原生事件。

### RCheckbox

使用 `<RCheckbox label="Notify team" v-model:checked="notify"/>` 绑定布尔值。省略绑定时由组件维护状态，可用 `:default-checked="true"` 设置初值。单向绑定 `:checked` 时，父级决定是否接受 `@update:checked` 请求。混合态沿用 HTML 复选框的独立布尔属性，可用 `:default-indeterminate="true"` 设置初始混合态，或绑定 `:indeterminate` 由父级管理。通过 `size="large"`、`shape="circular"` 和 `label-position="before"` 调整外观。无可见标签时提供 `aria-label`。

原生 input 和 change 监听器均接收 Event。取消点击会恢复原状态，两个事件都不会派发。React 回调在取消点击时仍可能观察到尝试值，浏览器对照单独记录这个差异。

### RRadioGroup 和 RRadio

使用 `<RRadioGroup aria-label="Format" v-model:value="format">` 组织选项，为每个 RRadio 设置唯一的字符串值和标签。无绑定时用 `default-value` 指定初始选项。省略默认值时不选中任何选项，即使某个选项的值为空字符串。通过 `layout="horizontal"` 横排显示，或通过 `layout="horizontal-stacked"` 将标签放在指示器下方。

选项从组继承名称、选中值、布局、禁用状态和必填状态，显式属性优先。原生 change 事件从输入元素冒泡。受控父级可以接受或拒绝独立的 `@update:value` 请求。

### RSwitch

使用 `<RSwitch label="Auto sync" v-model:checked="sync"/>` 双向绑定开关。使用本地状态时省略绑定，通过 `:default-checked="true"` 设置初始开启。省略可见标签时通过 `aria-label` 提供无障碍名称。

原生复选框提供 switch 角色。原生 input 和 change 事件独立冒泡，组件通过 `@update:checked` 请求更新，父组件可保留绑定值来拒绝更新。使用 `disabled-focusable` 让不可用的开关保留在 Tab 顺序中。通过 `indicator` 插槽替换装饰滑块。

### RSelect

在 `<RSelect label="Format" v-model:value="format">` 中放置原生 `<option>`。使用本地状态时通过 `default-value` 设置初始值。省略该属性时由原生选择框决定初始项，显式传入空字符串时匹配值为空的选项。

用 `:select-tab-index="-1"` 让 Tab 键跳过内部选择框，同时保留显式聚焦能力。
绑定 `i32` 后可将其改为 `0`，恢复正常的 Tab 导航顺序。省略此属性时采用原生默认值。
如需禁止交互，请使用 `disabled`。示例见 [Tabs.rv](../examples/selects/src/Tabs.rv)。

在 `tools/reference` 运行 `node select_tabs.cjs`，将输出目录作为 `$reference`，
回到工作区根目录运行 `python -B tools/select_tabs.py $cli $renderer $reference`。
追加 `--recheck <原采集输出目录>` 可离线复核。

使用 `Event` 监听原生 `input` 和 `change`，通过 `event.target().value` 读取本次尝试的值。受控父组件可在收到 `@update:value` 时保留原值。示例中外层先收到 input，随后收到组件的更新请求，最后收到冒泡的 change。

### RSpinButton

用 `<RSpinButton label="Hours" :min="0" :max="8" :step="0.25" v-model:value="hours"/>` 绑定 Rust 的 `hours: f64` 字段。本地状态使用 `default-value`，初始值默认为零。`step-page` 控制 Page Up 和 Page Down 的步长。省略 `precision` 时根据步长确定小数位数。
步长采用科学计数法时，Fluent 按尾数的小数位数推算精度。
例如 `1e-7` 推算为零位，`1.25e-7` 推算为两位。若希望每次增减千万分之一，
请设置 `:precision="7"`。非零数值的绝对值小于 `1e-6` 或大于等于 `1e21` 时，
编辑框使用科学计数法。自定义显示文本保持原样。

在 `tools/reference` 运行 `node spin_precision.cjs`，将打印的目录作为 `$reference`，
回到工作区根目录运行 `python -B tools/spin_precision.py $cli $renderer $reference`。
追加 `--recheck <原采集输出目录>` 可复用原记录。

需要显示单位时，同时绑定 `:value` 和 `:display-value`。用 `@update:display-value` 接收用户提交的 `String` 文本，用 `@update:value` 接收步进产生的 `f64` 数值。父组件决定如何解释或拒绝文本。两种处理方式见 `examples/spins/src/Measurements.rv`。

可用的步进按钮会在悬停和按下时变色。按住上下方向键或翻页键会高亮对应按钮，松键或失焦后恢复。禁用的按钮保持原色。

非受控输入框已有数值时忽略 `display-value`。使用 `default-empty` 时，首次提交数值前显示这段文字。省略初始值时默认为零。数值编辑读取开头的有限十进制数，支持指数。舍入前，`3.5 kg` 解析为 `3.5`，`3,5` 解析为 `3`。需要按地区处理小数点时，请由父组件解析文本。

输入框保留编辑中的文本，按 Enter 或移出焦点时提交，按 Escape 恢复上次提交值。方向键在边界内步进，设置上下限后可使用 Home 和 End。Tab 跳过两个步进按钮。父组件可保留原值来拒绝更新。长按按钮 300 毫秒后开始连续步进并逐渐加速。到达边界后继续按住可重复请求同一边界值。指针移出或松开时停止计时。React 参考实现在按钮刚变为禁用时松开仍可能继续请求。父组件拒绝指针请求后，再次按下会从上次请求的值继续步进。若新值等于未改变的绑定值，则不发送更新并保留上次请求的位置。开始编辑或属性变更会重置该位置。Escape 恢复显示文本，原始 aria-valuenow 属性可保留草稿，直到绑定数值改变。无障碍树中的数值受上下限约束。

一次长按中的重复请求沿用按下时的步长、精度和上下限。父级更新数值可以改变下一次步进的起点。显示值使用当前精度。若长按中途缩窄范围，按钮立即反映新范围，下一次按下才按新范围步进。受控父级可拒绝超出新范围的请求。

[精度示例](../examples/spins/src/HoldPrecision.rv) 在第 150 毫秒更改步长或显式精度。在 `tools/reference` 运行 `node spin_hold_precision.cjs`，把输出目录作为 `$reference`，回到工作区根目录执行 `python -B tools/spin_hold_precision.py $cli $renderer $reference`，核对长按、释放及再次按下。

可写数字框会阻止 Page Up 与 Page Down 滚动页面，方向键保留编辑框的默认光标移动。受控框等待父级确认。即使父级接受，文档冒泡时也可能读到旧值。

若要由父组件解析输入，请开启 `text-commit`。用户改动草稿并按 Enter 或移出焦点时，`@update:display-value` 会收到保留空白和单位的原文，包括清空后的空字符串。此时不会因解析草稿再发数值请求。父组件可以更新 `:value` 接受输入，也可以保留原值。步进仍用 `@update:value`。非受控框会自行解析有效草稿以更新本地显示。见[文本提交示例](../examples/spins/src/Commit.rv)。

[按键取值示例](../examples/spins/src/KeyValues.rv)对同一组 React 按键记录分别检查默认数值模式和文本提交模式。两组命令都保留原始差异，有差异时退出码为 1。

```powershell
Push-Location tools/reference
try { $capture = node spin_key_values.cjs
    if ($LASTEXITCODE) { throw 'Chrome' }
    $web = (Resolve-Path $capture).Path
} finally { Pop-Location }
python -B tools/spin_key_values.py $cli $renderer $web
python -B tools/spin_key_values.py $cli $renderer $web --text-commit
```

单独检查直接失焦、重复提交、带单位的输入和拒绝更新。

```powershell
Push-Location tools/reference
try {
    $capture = node spin_commit.cjs
    if ($LASTEXITCODE) { throw 'Chrome' }
    $web = (Resolve-Path $capture[0]).Path
} finally { Pop-Location }
python -B tools/spin_commit.py $cli $renderer $web
```

如果需要区分人数待定和零人，可以显式指定空初值。

```html
<RSpinButton label="Review team size" default-empty display-value="Pending" :min="3" :max="7"/>
```

初始时原生数值为空。在这个范围内，第一次按向上键请求 4。首次提交数值前，编辑中按 Escape 恢复 `Pending`。受控 `empty` 输入框还会把这段文字写入 `aria-valuetext`。非受控输入框的可访问文本取自显示内容。可运行[三种初始状态示例](../examples/spins/src/Pending.rv)或打开 Gallery 的 Numbers 页面。

手动提交超出范围的数字时，输入框保留该数字，无障碍数值按上下限约束。下一次步进时按上下限约束计算结果。到达边界后，对应方向的按钮禁用。

长按步进按钮时，松开、取消或移出按钮都会停止计时。即使祖先拦截了
`mouseup`，发起步进的指针松开时仍可通过 `pointerup` 停止计时。
[释放示例](../examples/spins/src/Release.rv) 演示了这种情况。
[边界示例](../examples/spins/src/Limits.rv) 分开记录组件发出的请求和文档捕获到的事件。

用 `default-empty` 让非受控输入框从空值开始。受控模式同时绑定 `:empty="is_empty"` 和 `:value="amount"`，并处理 `@update:value`。省略属性和显式传入 `None` 的解码结果相同，因此 `empty` 优先。空值时首次按下步进按钮会从最小值（未设时为零）步进一步，结果受上下限约束，本次不启动连发。接受、拒绝与重置示例见 `examples/spins/src/Empty.rv`。

缺少 `aria-valuenow` 时，原生无障碍树保留数值缺省状态。Chrome 即使在最小值为 3 时也会报告零。`tools/spin_empty.py` 严格对照仍记录这项差异。可访问文本跟随编辑器显示内容，原始 `aria-valuetext` 仍可保留 `Pending`。本地化格式仍待实现。

#### 浏览器兼容的数值快照

从 `tree` 或 `inspect` 中取同一个 SpinButton 的原始 `ariaValueNow` 和已限幅的 `accessibleValueNow`，传给 `SpinButtonAxValue::from_snapshot`。先确认两个字段都存在，再读取可空值。两个字段均为 null 时快照有效。只有一个为 null 或数值非有限时，构造函数返回 `None`。

```rust
use rufluent::SpinButtonAxValue;

let missing = SpinButtonAxValue::from_snapshot(None, None).unwrap();
assert_eq!(missing.native(), None);
assert_eq!(missing.or_zero(), 0.0);
let price = SpinButtonAxValue::from_snapshot(Some("0.2"), Some(0.2)).unwrap();
assert_eq!(price.or_zero(), 0.2);
assert_eq!(price.chrome(), Some(0.20000000298023224));
```

`native()` 保留缺省状态，`or_zero()` 仅为空值补零，`chrome()` 还会模拟 Chrome 159 的单精度舍入，超出有限单精度范围时返回 `None`。例如下限为 3 时，原始属性缺省会投影成 0，显式空字符串对应的原生无障碍数值 3 仍为 3。兼容值只用于输出，切勿回写模型、ARIA 属性或系统无障碍接口。编辑框内容和无障碍文字保持不变。

单组检查时，可给 `tools/spin_edit.py` 或 `tools/spin_empty.py` 追加
`--spin-ax $adapter`，其中 `$adapter` 为下文构建的可执行文件。保留原场景参数并追加
`--recheck $capture` 即可复用旧记录。新输出目录中的 `report.json` 保留严格结果，
`spin-ax.json` 单列原生值、缺省补零值、Chrome 兼容值、参考文件哈希与各模式剩余断言数。
退出码仍按严格结果计算，其他字段的差异计入全部三种模式。

完成 prepare 后，执行 `cargo build --locked -p rufluent-spins --example spin_ax` 构建示例。给[验收汇总命令](parity.md)追加 `--spin-ax 可执行文件路径`，即可同时查看两种兼容结果。退出码仍由原有严格检查决定。同时传入 `--spin-ax-report` 可将每次读取的原始值、所在步骤和两种兼容值导出至 `target/rust`。

打开报告目录中的 `index.html` 即可离线筛选分组、主题、倍率和缺省值。切换差异视图可逐行核对原生值、`or_zero`、`chrome` 与浏览器读数。页面内嵌本次报告，筛选不会改变原始判定或退出码。

查看报告中的 `numericByGroup`，可按场景核对读取次数、缺省次数和三种模式下的差异数。显式零和空字符串均计为已设置。`indexedRendererRevisions` 列出各索引套件的渲染器版本。版本不一致时，汇总字段 `renderer` 为 null。

单独核对 SpinButton 补充测试时，把 `$index` 设为固定的 JSON 索引，`$replay` 设为已完成的回放目录，`$adapter` 指向 Rust 示例可执行文件。报告范围标记为 `spin-supplement`，逐条保留原始属性、原生数值、两种兼容值和浏览器参考值。退出码 1 表示严格对照仍有差异，2 表示参数或证据无效。

```powershell
python -B tools/parity_totals.py --spin-only --spin $index $replay --spin-ax $adapter --spin-ax-report
```

### RSlider

通过 `--colorCompoundBrandBackground`、`--colorCompoundBrandBackgroundHover` 和 `--colorCompoundBrandBackgroundPressed` 设置进度和滑块的颜色。未填充的轨道使用 `--colorNeutralStrokeAccessible`，刻度与滑块内圈使用 `--colorNeutralBackground1`。禁用时沿用中性禁用色。在 `examples/sliders/src/Palette.rv` 中用 Tab 聚焦第一个滑块，按 Enter 切换示例主题。内层 Provider 保留浅色。这个快捷键由示例绑定。

在 `tools/reference` 运行 `node slider_themes.cjs`。回到仓库根目录，运行 `python -B tools/slider_themes.py <CLI> git <参考目录>`，一次核对两种主题及两种倍率。加 `--recheck <原生目录>` 可离线复算。

通过 `<RSlider label="Volume" :min="0" :max="10" :step="0.5" v-model:value="volume"/>` 绑定 Rust 的 `volume: f64` 字段。使用 `default-value` 设置本地初值。默认范围为 0 到 100，初值为零并限制在有效范围内。`size="small"` 使用紧凑样式，`:vertical="true"` 使数值向上递增。用 CSS 设置水平宽度或垂直高度。提供可访问名称，或放进带标签的 RField。

键盘操作和拖动由原生范围输入处理。`@input` 和 `@change` 接收原始 DOM Event，可用 `event.target().value.as_deref()` 读取字符串。组件在输入阶段通过 `@update:value` 请求更新数值。Gallery 的 Numbers 页让滑块和数字输入框共用一个值。显式正步长会显示重复刻度，验收脚本核对动态步长变化前后的物理像素位置。强制颜色仍未验收。

### RLink

有目标地址时使用 `<RLink href="#typography" @click="open_type">查看字号</RLink>`，组件渲染为锚点。执行操作时使用 `<RLink @click="reset">重置</RLink>`，组件渲染为按钮。两者共用默认插槽。设置 `appearance="subtle"` 使用中性色文字，设置 `:inline="true"` 保持下划线。使用 `:disabled="true"` 禁用，或使用 `:disabled-focusable="true"` 让禁用项保留在键盘导航顺序中。

点击处理器接收原始 `PointerEvent`。Gallery 在切换内部页面前调用 `event.prevent_default()`，独立示例也会取消导航。当前宿主尚未实现自动打开外部地址。

## 选项卡

使用 `RTabList` 组织多个 `RTab`。为列表提供可访问名称，每个选项卡使用唯一字符串值和可访问名称。

```html
<RTabList aria-label="项目视图" default-selected-value="Overview" @tab-select="select_view">
  <RTab value="Overview">概览</RTab>
  <RTab value="Private" :disabled="true">私有</RTab>
  <RTab value="Timeline">时间线</RTab>
</RTabList>
```

在 `RTabList` 上设置 `appearance`。默认的 `transparent` 和 `subtle` 均在选中项边缘显示指示线，`subtle` 还会在悬停和按下时改变底色。`subtle-circular` 用描边区分选中项，`filled-circular` 用实色填充。两种圆形外观均省去指示线和滑动动画。用法见 [Appearances.rv](../examples/tabs/src/Appearances.rv)。运行 `node tabs.cjs --appearances` 和 `node tabs.cjs --appearances --pointer` 分别采集键盘与指针对照。

带文字的选项卡默认用隐藏的半粗标签预留选中后的宽度，未选中时会额外渲染一次默认插槽。在 `RTabList` 或 `RTabListProvider` 上设置 `:reserve-selected-tab-space="false"`，可让标签只渲染一次，此时选中项改变可能引起宽度变化。[Space.rv](../examples/tabs/src/Space.rv) 演示动态切换，并保留一组使用默认值的列表作为对照。

通过 `#icon` 具名插槽提供装饰图标。SVG 的宽高设为 `1em`，填充使用 `currentColor`，即可跟随选项卡状态变色。小号和中号使用 20px 图标，大号使用 24px 图标。纯图标选项卡省略默认插槽并提供 `aria-label`。两种布局见 [Icons.rv](../examples/tabs/src/Icons.rv)。

Rust 方法 `fn select_view(&mut self, value: String)` 接收选择请求，包括重复选择。需要双向同步时使用 `v-model:selected-value="view"`，示例见 [Models.rv](../examples/tabs/src/Models.rv)。父组件可传入 `selected-value` 控制选中项，只有父组件更新该值后选中状态才会改变。方向键沿列表方向移动焦点，Enter 或空格确认选择。启用 `:select-tab-on-focus="true"` 后，点击新的选项卡可能先因聚焦、再因激活而收到两次请求。对应内容由父组件管理。

在 `tools/reference` 下分别运行 `node tabs.cjs`、`node tabs.cjs --reentry` 和 `node tabs.cjs --pointer`。准备好 `rufluent` 和 `rufluent-tabs` 两个包后，回到仓库根目录，分别对三个参考目录运行 `python -B tools/tabs.py <cli> <ruvis-crate> <reference-directory>`。三个浏览器命令分别追加 `--icons` 后可生成图标参考目录，使用同一脚本复验。

完整动效使用 `node tab_motion.cjs` 采集，再运行 `python -B tools/tab_motion.py <cli> <ruvis-crate> <reference-directory>`。选中状态立即更新，指示线根据旧选项卡的位置和尺寸，在 300ms 内移动到新位置。悬停线保留在当前指针所在的选项卡上。减弱动态效果时关闭过渡。

## 折叠面板

```html
<RAccordion :multiple="true" :collapsible="true" @item-toggle="record">
  <RAccordionItem value="notes">
    <RAccordionHeader>Release notes</RAccordionHeader>
    <RAccordionPanel><span>Changes in this release</span></RAccordionPanel>
  </RAccordionItem>
</RAccordion>
```

同一组中的每个条目使用唯一字符串值。将返回 `Option<Vec<String>>` 的方法绑定到 `:default-open-items` 设置初始值，或绑定到 `:open-items` 由父级控制。单选时只取首个默认值。禁止收起最后一项时，该标题仍可获得焦点。Tab 会跳过显式禁用的条目。

用接收 `Vec<String>` 的方法处理 `@update:open-items`，由父级决定是否写回。`@item-toggle` 传递条目值和请求展开的列表，方法签名为 `fn record(&mut self, value: String, items: Vec<String>)`。按钮保留原生点击事件。面板关闭后卸载内部内容。[App.rv](../examples/accordion/src/App.rv) 展示尺寸、尾部箭头和受控拒绝，[Lifecycle.rv](../examples/accordion/src/Lifecycle.rv) 展示嵌套与重开。

标题的 `size` 支持 `small`、`medium`、`large` 和 `extra-large`。通过 `expand-icon-position="end"` 将箭头移到末尾，使用 `#icon` 插槽传入装饰图标。展开时面板测量内容高度，过渡结束后恢复自然高度。收起时立即通过 `inert` 将内部控件移出焦点和交互范围。用 `examples/accordion/lifecycle.json` 回放 `examples/accordion/src/Lifecycle.rv` 验证该行为。

## 卡片

用 `RCard` 组织相关内容。将 `RCardPreview` 作为直接子项时，预览贴边显示。需要保留内边距时，在预览外包一层 div。预览支持 `#logo` 插槽，卡片的 `#floatingAction` 插槽可放独立操作。

两个插槽的位置跟随最近的 `RFluentProvider`。LTR 下，徽标位于预览左下角，浮动操作位于卡片右上角。RTL 下，两者左右镜像。局部 `dir` 可以改变文字方向，两个插槽仍跟随提供方。[Corners.rv](../examples/cards/src/Corners.rv) 并排展示了继承方向、指定 LTR 和指定 RTL 三种情况。

```html
<RCard aria-label="Report" appearance="outline">
  <RCardHeader>
    <template #header><span>Quarterly report</span></template>
    <template #description><span>Finance team</span></template>
  </RCardHeader>
  <RCardFooter>
    <RButton @click="save()">Save</RButton>
    <template #action><RButton @click="share()">Share</RButton></template>
  </RCardFooter>
</RCard>
```

标题区还支持 `#image` 与 `#action`。页脚将 `#action` 放在末端。[卡片示例](../examples/cards/src/App.rv) 展示横向布局、三种尺寸和四种外观。

可选卡片需要提供可访问名称。用 `:default-selected="false"` 启用本地选择，或通过 `:selected="value"` 让父级控制选中状态。父级通过 `@update:selected` 决定是否写回。`@selection-change` 通知请求的布尔值，父级拒绝时也会收到。复选框按 Space 时，click 与 change 各产生一次同值请求，请直接使用请求值。详见 [Choice.rv](../examples/cards/src/Choice.rv)。

提供 `#floatingAction` 后，卡片会省略选择复选框。请确保浮动操作可用键盘访问。Tab 顺序内的子按钮只处理自身点击。点击 `tabindex="-1"` 的子按钮时也会触发卡片选择，这与 Fluent UI 一致。参见 [Targets.rv](../examples/cards/src/Targets.rv)。

## 弹出层

```html
<RPopover aria-label="Report actions" positioning="below-start" size="small">
  <template #trigger>Report tools</template>
  <RButton @click="export_report()">Export report</RButton>
</RPopover>
```

将触发按钮的文字放在 `#trigger` 插槽中。`RPopover` 组合 `RPopoverTrigger` 与 `RPopoverSurface`，使用原生按钮和非模态手动弹出层。传入的名称用于表面分组。打开时聚焦首个可用操作，Escape 将焦点移回触发按钮。点击外部按钮会关闭弹出层并执行该按钮的操作。

默认位置 `above-center` 在上方居中。`above-start` 和 `below-start` 分别在上方和下方对齐触发按钮的行内起始边。侧方位置 `before-top` 和 `after-top` 跟随提供方的文字方向，RTL 下的 `after-top` 请求在左侧显示。用 `left-start` 或 `right-start` 可指定物理方向。`small`、`medium` 和 `large` 的内边距分别为 12、16 和 20 CSS 像素。省略外观属性使用默认背景，另有 `inverted` 与 `brand`。参见[独立示例](../examples/popovers/src/App.rv)。

用 `:default-open="true"` 指定初始打开。需要父级控制时绑定 `:open="shown"` 并处理 `@update:open`。`@open-change` 通知请求的布尔值，即使父级拒绝也会收到。父级直接改值不会触发请求。拒绝 Escape 时保留面板和内部焦点，拒绝外部点击关闭时允许外部按钮获得焦点。参见[受控示例](../examples/popovers/src/Controlled.rv)、[初始打开](../examples/popovers/src/Initial.rv)和[本地状态](../examples/popovers/src/Local.rv)。

用 `:with-arrow="true"` 显示箭头，小尺寸预留 6 CSS px，其余尺寸预留 8 CSS px。[箭头示例](../examples/popovers/src/Arrows.rv)覆盖上方居中和下方起始对齐。打开时以及打开期间属性改变时，组件在布局后测量触发按钮与面板。面板打开期间还会监听视口变化。箭头跟随面板的实际位置并避开圆角。调整窗口大小时保留首次入场方向，换边时不会再次淡入。

[边缘示例](../examples/popovers/src/Edges.rv)覆盖 LTR 和 RTL 下的纵向与横向翻转。打开 Options，将窗口宽度从 600 调到 800 CSS 像素，面板会从左侧移到右侧。恢复到 600 CSS 像素时，面板移回左侧。反色与品牌色面板在入场动画中仍有部分边缘和 Chrome 存在差异。

[滚动示例](../examples/popovers/src/Scroll.rv)将两个触发按钮放在各自的滚动容器内。按 Tab 和 Enter 打开 Details，向下滚动左栏，直到按钮接近顶部。此时面板翻到按钮下方，箭头移到面板上边缘。反向滚动可以恢复原位。按 Escape 将焦点还给 Details，在 Status 上重复操作可以查看 RTL 下的右对齐效果。带箭头的面板在打开期间监听触发按钮祖先的滚动事件，关闭时释放订阅。

## 工具提示

用 `v-bind="trigger"` 将作用域插槽参数绑定到一个触发器。使用 `relationship="description"` 补充无障碍描述，使用 `label` 以提示内容命名控件，使用 `inaccessible` 展示重复的视觉信息。默认显示和隐藏延迟各为 250 毫秒，可通过 `:show-delay` 和 `:hide-delay` 指定毫秒数。按 Escape 关闭提示并保留焦点。[示例](../examples/tooltips/src/App.rv)也展示了反色外观和下方起始对齐。

```html
<RTooltip content="Save changes" relationship="description">
  <template #default="trigger">
    <RButton v-bind="trigger">Save</RButton>
  </template>
</RTooltip>
```

用可选的 `#content` 插槽排版非交互文字。必填的 `content` 属性要提供
含义相同的纯文本，让提示关闭时的触发器仍有无障碍名称或描述。
提示跟随提供器的阅读方向，连续长单词也会在 240px 的宽度上限内换行。
需要交互时请使用弹出面板。[双向示例](../examples/tooltips/src/Direction.rv)
并排展示了两列方向相反的[提示内容](../examples/tooltips/src/HintColumn.rv)。
按 Tab 在触发器间移动，按 Escape 关闭提示并保留焦点。

添加 `with-arrow` 可让箭头指向触发器。触发器与提示框的间距从 4 增加到
10 个 CSS 像素。箭头按实际弹出方向定位，窗口顶部空间不足时会随提示框
翻到下方。用 Tab 浏览[箭头示例](../examples/tooltips/src/Arrow.rv)，
还可以查看反色外观、RTL 下的 `below-start` 和右侧的 `right-start`。
打开提示后，箭头还会随窗口大小变化和触发器祖先容器的滚动重新定位。
关闭提示时会释放这些监听。

在[换边示例](../examples/tooltips/src/Reflow.rv)中按 Tab 聚焦 Share，
滚动左侧面板使按钮接近顶部，提示会翻到按钮下方。滚回原位后按 Escape，
再按 Tab 聚焦 Save。把窗口从 600 加宽到 800 个 CSS 像素，提示会从
按钮左侧移到右侧。恢复原宽度后，提示回到左侧。

绑定 `:visible="shown"` 并处理 `@update:visible`，父组件可以接受或拒绝请求。`@visible-change` 会收到请求的布尔值，即使父级拒绝也会收到。父级直接改值不会触发通知。[受控示例](../examples/tooltips/src/Controlled.rv)使用 80 毫秒显示延迟和 120 毫秒隐藏延迟。[切换示例](../examples/tooltips/src/Switch.rv)记录新提示显示和原提示关闭的先后顺序。

## 内联抽屉

末端抽屉在横向弹性容器中排在工作区之后，底部抽屉使用纵向容器。父组件控制 `open`，默认关闭。小号、中号和大号的尺寸分别为 320px、592px、940px。全宽模式使用视口宽度，底部全高模式使用容器高度。弹性布局会根据可用空间缩小抽屉。

[独立示例](../examples/drawers/src/App.rv) 展示导航和标题的 `#action` 插槽。抽屉外应保留重新打开的入口。退出动画结束后默认卸载内容。如需保留子组件状态，可设置 `:unmount-on-close="false"`，参见[生命周期示例](../examples/drawers/src/Lifecycle.rv)。在 Gallery 的 Cards 页选择 Report details 即可体验。

## 模态对话框

```html
<RDialog>
  <template #trigger>Open report</template>
  <RDialogSurface>
    <RDialogBody>
      <RDialogTitle>Save changes?</RDialogTitle>
      <RDialogContent>The report has unsaved changes.</RDialogContent>
      <RDialogActions>
        <RDialogTrigger>Cancel</RDialogTrigger>
        <RDialogTrigger appearance="primary" @click="save()">Save</RDialogTrigger>
      </RDialogActions>
    </RDialogBody>
  </RDialogSurface>
</RDialog>
```

可选插槽 `#trigger` 提供打开按钮。使用 `:default-open="true"` [默认打开对话框](../examples/dialogs/src/Triggerless.rv)或由父组件在外部控制时，可省略这个插槽。每个面板为二级标题提供唯一 ID。打开后焦点进入对话框，Tab 与 Shift+Tab 在内部操作之间循环。面板中的 `RDialogTrigger` 会先执行点击处理器，若点击未被取消，再请求关闭对话框。若打开前焦点在触发器上，Escape 和内部按钮关闭时焦点会返回触发器。初始打开前没有焦点或点击遮罩关闭时，关闭后焦点为空。

使用[标题操作插槽](../examples/dialogs/src/TitleAction.rv)在标题旁放置可选控件。只有标题用于命名对话框。放在这里的关闭按钮排在底部操作之前。

```html
<RDialogTitle>
  Save changes?
  <template #action><RDialogTrigger>Close</RDialogTrigger></template>
</RDialogTitle>
```

`RDialogActions` 默认使用 `position="end"`。可以用 `position="start"` 添加[另一组操作](../examples/dialogs/src/Actions.rv)，例如帮助按钮。将起始组写在前面，让键盘顺序与阅读顺序一致。只有[一组操作](../examples/dialogs/src/Fluid.rv)时，可用 `:fluid="true"` 让它跨越所有网格列，同时保留选定的对齐方式。

视口宽度不超过 480 CSS 像素时，操作按钮纵向排列并铺满可用宽度。视口高度不超过 359 CSS 像素时，由面板处理纵向滚动。调整窗口大小时对话框保持挂载。
在这个高度范围内，面板会在行尾一侧加宽透明边框并减小内边距。在 `RFluentProvider` 上设置 `dir="rtl"` 后，这两处调整移到左侧。参见 `examples/dialogs/src/ResizeRtl.rv`。

对话框打开时，面板从 85% 放大到原尺寸，面板和遮罩同时淡入。关闭时反向过渡。两种过渡各用 250 毫秒，开启减少动效时各用 1 毫秒。关闭请求生效后，对话框和焦点范围会保留到遮罩退出结束。父组件可在[退出途中重新打开](../examples/dialogs/src/Interrupt.rv)。要让退出动画完成，请保留组件挂载并更新 `:open`。

在 tools/reference 中运行 `node dialog_motion.cjs` 录制基线，回到工作区运行 `python -B tools/dialog_motion.py $cli $renderer $recording`。用 `& $cli test -p rufluent-dialogs examples/dialogs/src/Interrupt.rv --engine native --scenario examples/dialogs/interrupt.json --ruvis-path $renderer --motion no-preference` 检查中途重新打开。

使用 `modal-type="alert"` 显示[警告对话框](../examples/dialogs/src/Alert.rv)。它与普通模态框共用布局，并向辅助技术提供 `alertdialog` 角色。点击遮罩会清空焦点，对话框保持打开，不发出关闭请求。按 Tab 可回到第一个操作，焦点在框内时按 Escape 可请求关闭。[模式切换示例](../examples/dialogs/src/Modes.rv)演示如何在切换角色时保留焦点和标题关联。

[父组件控制示例](../examples/dialogs/src/Controlled.rv)绑定 `:open` 并处理 `@update:open`。组件事件 `@open-change` 单独报告请求的布尔值和原因，原因取值为 `triggerClick`、`escapeKeyDown` 或 `backdropClick`。[嵌套示例](../examples/dialogs/src/Nested.rv)展示各层的独立行为。

## 模态抽屉

按源码顺序将 [ROverlayDrawer](../examples/drawers/src/Overlay.rv) 放在打开按钮与下一个控件之间。绑定 `:open`，处理 `@update:open`。使用一个 `RDrawerHeaderTitle` 为对话框提供名称。操作插槽位于标题之外，正文可独立滚动。

默认从行首打开，`position="end"` 从行尾打开，`position="bottom"` 从底部打开。小、中、大三档分别为 320、592 和 940 个 CSS 像素，上限为视口尺寸。full 占满视口。

[RDrawer](../examples/drawers/src/Controlled.rv) 默认使用覆盖层，`drawer-type="inline"` 切换为内嵌面板。按 Escape 或点击遮罩时先发出 `update:open(false)`，随后发出 `open-change(false, reason)`，原因分别为 `escapeKeyDown` 和 `backdropClick`。保持绑定值不变即可拒绝关闭。面板内的操作按钮可由父组件直接关闭面板。

关闭后焦点清空。启用 `tab-origin="end"` 时，下一次 Tab 或 Shift+Tab 会移到最后一个可停靠的控件，在[覆盖层示例](../examples/drawers/src/Overlay.rv)中是 After。宿主复现最终焦点位置，不创建 Portal 哨兵元素。覆盖层动画、非模态展示和自定义挂载位置尚未验收。

## 消息栏

准备组件库和示例后运行 `cargo run --locked -p rufluent-messages`。
[示例](../examples/messages/src/App.rv) 用 `RMessageBarGroup` 组合消息，并用 CSS 设置间距。
在 `RMessageBarBody` 中放置一个 `RMessageBarTitle` 为消息组命名。
`RMessageBarActions` 中的按钮默认使用小号，按钮显式传入的尺寸优先。
在按钮上监听原生 `@click`，由消费方控制关闭和重试。

意图默认为 `info`，另支持 `success`、`warning` 和 `error`。
可用 `shape="square"`、`layout="multiline"`、装饰性 `#icon` 插槽或 `:hide-icon="true"` 调整外观。
图标保留 [Fluent 原许可](../crates/rufluent/licenses/fluent-icons.txt)。

组件在挂载和播报优先级变更时提交正文与操作文本。信息默认使用 polite，其他意图使用 assertive。
可用 `politeness` 显式指定优先级。同一帧多条播报请求可能相互覆盖，实际读屏效果仍需单独验证。

默认的 `layout="auto"` 通过边框盒观察器和单行内容所需宽度判断何时将操作区移到下方。
也可使用 `layout="singleline"` 或 `layout="multiline"` 固定布局。参见[消息栏示例](../examples/messages/src/App.rv)。

## 局部主题

从 `rufluent::views` 导入 `RFluentProvider`。省略 `theme` 时，最外层 Provider 跟随系统明暗偏好使用 Web 配色。
嵌套 Provider 继承全部 459 个 CSS 自定义属性，包括中间容器覆盖的值。只设置 `dir="rtl"` 会改变方向并保留配色。
显式指定主题时，该容器重新定义整套令牌。后代可通过 `var(--colorBrandBackground)` 引用品牌背景色。

在[嵌套示例](../examples/themes/src/Nested.rv)中，前两行均使用 `webDark`，包括第二行的 RTL 区域。第三行显式指定 `webLight`。
可选项为 `webLight`、`webDark`、`teamsLight`、`teamsDark`、`teamsLightV21`、`teamsDarkV21` 和 `teamsHighContrast`。

```html
<RFluentProvider theme="teamsDark">
  <RButton appearance="primary">保存</RButton>
  <RHighContrast><RButton>审阅</RButton></RHighContrast>
</RFluentProvider>
```

旧入口 `RTheme` 转发同一套主题选项，`RHighContrast` 在局部使用 `teamsHighContrast`。
[独立示例](../examples/themes/src/App.rv) 演示动态切换。视觉测试覆盖容器文字、背景、品牌色块和默认、主要及禁用按钮。
仍使用固定颜色或系统明暗规则的组件需要逐项迁移。

[选择控件示例](../examples/themes/src/Choices.rv)在 Provider 内的容器上分别设置普通品牌色和复合控件品牌色。只设置 `--colorBrandBackground` 不会改变勾选框或开关的选中色。

| 主题变量 | 使用位置 |
| --- | --- |
| `--colorCompoundBrandBackground` | 选中复选框的填色和打开的开关轨道 |
| `--colorCompoundBrandStroke` | 半选复选框和选中单选框的边框 |
| `--colorCompoundBrandForeground1` | 半选标记和单选圆点 |
| `--colorNeutralForegroundInverted` | 勾选标记和打开的开关滑块 |

前三项还需要分别设置 `Hover` 和 `Pressed` 变体，例如 `--colorCompoundBrandBackgroundPressed` 用于按下时的背景。嵌套 Provider 在未指定主题时继承复合控件配色。未使用 Provider 时，这些控件回退到默认网页浅色或深色。

## 静态表格

[表格示例](../examples/tables/src/App.rv)使用 `RFluentProvider` 为文字、分隔线与悬停背景提供主题变量。
用 `aria-label` 给表格命名。将 `RTableHeader` 和 `RTableBody` 放在 `RTable` 直属层级，
各行组内使用 `RTableRow`。列标题用 `RTableHeaderCell`，数据用 `RTableCell`。
组件采用原生 HTML 表格标签，列标题带 `scope="col"`，静态行不增加 Tab 停靠点。

`size` 默认为 `medium`，可选 `small` 和 `extra-small`。文字换行会撑高整行。
固定布局采用首行指定的像素列宽，其余列平分剩余宽度。各行需保持相同列数。
已验证折叠行分隔线。拖动和键盘调整列宽见 [Resize.rv](../examples/tables/src/Resize.rv)。跨行跨列尚未覆盖。

### 列排序

[排序示例](../examples/tables/src/Sort.rv)在表格上设置 `:sortable="true"`，
再用 `:sortable="false"` 单独关闭 Modified 列的排序。也可以仅启用某一列。
可排序表头包含原生按钮，Enter、空格和指针激活均通过原生点击事件冒泡到表头。
消费方排序后将当前列的 `sort-direction` 设为 `ascending` 或 `descending`，并清除其他列的方向。
未排序的可排序列使用 `aria-sort="none"`，静态列省略该属性并跳过 Tab。
可通过 `#sortIcon` 自定义装饰性箭头。

```html
<RTableHeaderCell :sortable="true" :sort-direction="file_direction" @click="sort_file()">
  文件
</RTableHeaderCell>
```

示例只在激活时对 Rust 状态中的两行数据排序。图库的 **View notifications** 页面可体验该交互。
箭头保留 [Fluent 图标许可](../crates/rufluent/licenses/fluent-icons.txt)。

### 图文单元格

[Layout.rv](../examples/tables/src/Layout.rv) 将主文字放在默认插槽，图标放在
`#media`，说明放在 `#description`。主列使用 `appearance="primary"`，主文字
为半粗体，媒体字号为 24px。普通列的媒体字号随表格密度取 20px 或 16px。
图标宽高设为 1em 即可跟随字号。设置 `truncate` 后，主文字过长时会显示省略号，
单元格的无障碍名称仍包含完整文字。[头像示例](../examples/tables/src/Avatars.rv) 中，媒体插槽内头像
按中、小、特小三档分别使用 32px、24px、20px，显式尺寸优先。主文字和说明
插槽不在该尺寸提供范围内。

### 行内操作

在[操作示例](../examples/tables/src/Actions.rv)中，`RTableCellActions` 与文字并列放入
单元格。按钮保留在 Tab 顺序中，鼠标悬停在行上或键盘焦点进入该行时显示。
设置 `visible` 可使操作常驻。容器在单元格右侧垂直居中，请为它留足空间。
在图库中按 **Tab** 移到 Choose 按钮，再按 **Enter** 或空格即可选择最近的文件。

### 选择行

[选择列示例](../examples/tables/src/Selection.rv) 在表头和数据行首位都使用
`RTableSelectionCell`，预留 44px 列宽。用 `indicator-label` 区分每个控件。
点击控件或单元格留白都会触发单元格的原生点击事件。消费方处理该事件并绑定
`checked`，表头用 `indeterminate` 表示部分选中。设置 `subtle` 后，未选中的
指示器在鼠标悬停或键盘焦点进入行时显示。

单选时设置 `type="radio"`，各行通过同一选中值决定状态。单选表头设置
`invisible` 可保留空单元格。[行样式示例](../examples/tables/src/Appearance.rv)
将 `appearance` 分别绑定到 `brand`、`neutral` 或 `none`。在图库中可以用空格
标记多个文件，排序时标记跟随文件。Choose 按钮可独立选取其中一个文件。

## 工具栏

[工具栏示例](../examples/toolbars/src/App.rv) 使用 `RToolbar`、`RToolbarGroup`、
`RToolbarDivider` 和 `RToolbarButton`。用 `aria-label` 区分多个工具栏。
横向工具栏的 `size` 控制内边距，普通按钮默认使用中号和 `subtle` 外观。
在工具栏上设置 `vertical` 会纵向排列各组并将分隔线转为水平。
在按钮上单独设置 `vertical` 可将图标排在文字上方。

四个方向键均可跨组循环，跳过禁用按钮。Home 和 End 分别到达首项和末项。
Tab 离开工具栏，Shift+Tab 返回上次聚焦的命令。Enter 和空格键触发原生点击。
在图库中打开 **Report details**，选择 **View notifications**，
用表格下方的 **Select files** 和 **Clear marks** 批量更新行复选框。

### 切换与单选命令

[Choices.rv](../examples/toolbars/src/Choices.rv) 展示两个
`RToolbarToggleButton` 和一组放在 `RToolbarRadioGroup` 中的
`RToolbarRadioButton`。为每个选择命令提供非空的 `name` 和 `value`，
普通命令请勿同时设置这两个属性。单选组提供无障碍名称，同名的单选按钮互斥。

非受控模式可通过 getter 返回 `Vec<(String, String)>`，将名称和值的配对列表绑定到
`:default-checked-values`。受控模式使用 `:checked-values`，即使传入空列表也保持受控。
`@checked-value-change` 依次收到组名和建议的新值列表 `Vec<String>`。
在已选单选项上再次按 Enter 仍会发出相同请求。父组件可通过保持绑定值不变拒绝请求。
示例中连续两次激活 Draft 会留下两条记录，按钮保持未按下状态。

## 标签

[标签示例](../examples/tags/src/App.rv)会记录每次请求。用 `RTag` 显示标签，加上
`dismissible` 后可移除。需要分开选择和移除时，在 `RInteractionTag` 中放置
`RInteractionTagPrimary has-secondary-action` 和
`RInteractionTagSecondary aria-label="Remove"`。为每个可操作的标签分配唯一值。
移除按钮的无障碍名称包含主按钮文本，例如“Emma Remove”。

在 `RTagGroup` 上设置 `selectable` 启用选择。用 `default-selected-values` 初始化本地选中项，
或用 `selected-values` 由父级控制。`@tag-select` 和 `@dismiss` 都传递标签值。
父级负责移除标签，Gallery 用条件模板演示。方向键在可用按钮间移动，
Home 和 End 跳到首尾。在移除按钮上按 Delete 或 Backspace 可请求移除。

[Removal.rv](../examples/tags/src/Removal.rv) 演示实际移除、禁用组及删除最后一个按钮后的 Tab 顺序。
[Compact.rv](../examples/tags/src/Compact.rv) 展示小号和超小号的双操作标签。
在工作区根目录运行
`ruvue test -p rufluent-tags examples/tags/src/Removal.rv --scenario examples/tags/removal.json --engine native --ruvis-path ../Ruvue/vendor/ruvis/crates/ruvis`。

[Controlled.rv](../examples/tags/src/Controlled.rv) 中，第一组自行更新选中项。
第二组由父级固定选中 Cherry，因此 Date 可以获得焦点并发出请求，仍保持未选中。

## 信息按钮和标签

[信息示例](../examples/info/src/App.rv)展示了独立按钮和三种尺寸的标签。
为独立按钮设置 `aria-label`。在标签上用 `html-for` 关联输入框，
点击标签文字仍能聚焦输入框，旁边的信息按钮可单独通过键盘访问。

```html
<RInfoButton aria-label="关于" info="查看报表说明"/>
<RInfoLabel html-for="notes" info="按回车键换行。">会议记录</RInfoLabel>
```

按 Enter 或空格打开说明，按 Escape 返回按钮，按 Tab 继续访问下一项。
[事件示例](../examples/info/src/Events.rv)记录 `@open-change` 通知。
焦点移到外部时说明会自行关闭，不发送这条通知。说明支持纯文字内容。
用 `:default-open="true"` 设置初始打开。独立按钮可绑定 `:open` 并通过
`@open-change` 处理开关请求。受控模式下，移走焦点后说明仍会保持打开，
直到父组件更新绑定值。[受控示例](../examples/info/src/Controlled.rv)展示了如何接受或忽略请求。

## 搜索框

[RSearchBox 示例](../examples/search/src/App.rv)用 `label` 指定无障碍名称，也可搭配
`RField`。用 `v-model` 绑定字符串。搜索框与普通输入框共用编辑器样式，支持
small、medium、large 三种尺寸和 outline、filled-darker、filled-lighter、underline 四种外观。
示例包含禁用、只读和无效状态。

```html
<RSearchBox label="查找已保存的名称" placeholder="输入名称" v-model="query"/>
```

在非空可编辑字段中按 Escape 可清空内容。清除按钮不占 Tab 顺序，
点击后更新模型并把焦点交回输入框。
[Events.rv](../examples/search/src/Events.rv) 在父级记录原生 input（I）、
change（C）和浏览器扩展 search（S）。点击清除按钮时，输入框失焦可能先提交编辑。
组件不会为本次点击额外合成 input 事件。需要同时跟踪两种清空方式时，请读取绑定值。

## 头像组

用 `aria-label` 给 `RAvatarGroup` 命名，每人对应一个 `RAvatarGroupItem`。
组内头像默认尺寸为 32。省略 `layout` 时头像分开排列，设为 `stack` 时圆形头像部分重叠。

```html
<RAvatarGroup aria-label="审阅人" layout="stack" :size="32">
  <RAvatarGroupItem name="Mary Jackson"/>
  <RAvatarGroupItem name="Dorothy Vaughan"/>
</RAvatarGroup>
```

在 `RFluentProvider` 上设置 `dir="rtl"` 可同时切换间距方向和自动生成的首字母顺序。
仅设置局部 HTML 方向会改变布局流向，保留原有的 Provider 上下文。
方向可填写小写 `ltr`、`rtl`，省略时继承上层设置。
[Direction.rv](../examples/avatar-groups/src/Direction.rv) 演示了运行时切换。
此示例未覆盖扇形布局和自动溢出。

可在渲染前调用 `partition_avatar_group_items(&people, AvatarGroupLayout::Stack, None)`
拆分切片。默认上限为 5，输入 6 人时，前 2 人进入溢出列表，后 4 人在组内展示。
两个切片均借用原始数据。扇形分组最多返回 3 个行内项，并将全部非空输入用作溢出列表。
此函数只负责分组。常规截断建议将上限设为 2 或更大。

### 头像组溢出名单

在可见成员之后放置 `RAvatarGroupPopover`，通过 `:count` 显式传入隐藏人数。
每位成员用原生 `li` 包裹。弹层中的头像为 24 像素，姓名通过头像提供给辅助技术，
旁边的文字不重复朗读。触发器小于 24 像素时默认显示图标，超过 99 人时计数显示为 99+。

```html
<RAvatarGroup aria-label="审阅人" layout="stack">
  <RAvatarGroupItem name="Mary Jackson"/>
  <RAvatarGroupPopover :count="2">
    <li><RAvatarGroupItem name="Ada Lovelace"/></li>
    <li><RAvatarGroupItem name="Grace Hopper"/></li>
  </RAvatarGroupPopover>
</RAvatarGroup>
```

设置 `:default-open="true"` 可在初始状态展开名单。受控模式绑定 `:open`，
并在 `@open-change` 中决定是否更新。保持原值即可拒绝请求。
参见 [Controlled.rv](../examples/avatar-groups/src/Controlled.rv)。

### 星级评分

用 `RRatingDisplay` 展示只读评分。星形按半星四舍五入，旁边的数字保留传入值。
紧凑模式显示一颗实心星。评价数按美式英语分组。需要补充上下文时，
可用 `aria-label` 覆盖自动生成的无障碍名称。

```html
<RRatingDisplay :value="4.5" :count="1234" color="marigold"/>
<RRating aria-label="服务评分" name="service" :step="0.5"
  :value="score" @update:value="propose"/>
```

`RRating` 使用原生单选框。整星每颗对应一个选项，半星每颗对应两个。
按 Tab 进入组，按方向键选择。每组使用不同的名称，也可省略名称让组件生成。
本地状态用 `:default-value` 初始化。受控模式用 `@update:value` 接收
`f64` 类型的请求。父组件可拒绝新值，同时保留键盘焦点。
参见 [Interactive.rv](../examples/ratings/src/Interactive.rv)。
使用半星时，在 `RFluentProvider` 上设置方向。RTL 下右半颗对应较低的分值。
局部 `dir` 可以改变星星的排列顺序，星内两个选区仍跟随提供器方向。
可用[方向示例](../examples/ratings/src/Direction.rv)对照。
示例使用标准星形图标，尚未覆盖自定义图标和随语言环境切换数字格式。

### 列表和独立选项框

[列表示例](../examples/lists/src/App.rv)用 RList 和 RListItem 生成 ul 和 li。
设置 `navigation-mode="items"` 后，上下方向键、Home 和 End 移动行焦点。
用 `@action` 接收行操作。单选和多选分别使用 `selection-mode="single"`
和 `selection-mode="multiselect"`。行值兼作元素 ID，请保证在文档内唯一。
`disabled-selection` 禁止选择，仍允许焦点进入。
`@selection-change` 和 `@update:selected-items` 传出 `Vec<String>`。
用 `:default-selected-items` 设置初值，或参考[受控示例](../examples/lists/src/Controlled.rv)
传入 `:selected-items` 决定是否接受请求。

[独立选项框](../examples/listboxes/src/App.rv)中，RListbox 保持焦点，
用 aria-activedescendant 指向活动选项。每个 ROption 需要显式传入组内唯一、
不含空白的值。ROptionGroup 可设置分组标签。用 `multiselect` 开启多选。
`@option-select` 传出当前操作的值和建议的选中集合。
`:default-selected-options` 初始化本地选择，`:selected-options` 由父组件控制。
[固定选中值示例](../examples/listboxes/src/Controlled.rv)会记录并拒绝请求。
多选时，RListbox 和 RCombobox 将新选中的键追加到末尾，取消选择时移除该键，
保留其余键的顺序。

[配色示例](../examples/listboxes/src/Palette.rv)在容器上设置主题令牌，嵌套的提供器可单独切换主题。
多选框的选中底色使用 `--colorCompoundBrandBackground`，勾选符号使用
`--colorNeutralForegroundInverted`，键盘焦点轮廓使用 `--colorStrokeFocus2`。
仅修改 `--colorBrandBackground` 不会改变多选框的选中底色。
局部方向可改变列表排列，选项文字仍继承提供器的对齐方式。

在[分组选项示例](../examples/listboxes/src/Direction.rv)中按 Reverse 切换提供器方向。
提供器决定分组标题和选项文字的对齐方式，包括换行后的文字。局部方向决定勾选标记
与文字的排列顺序。分组后还有另一组或普通选项时会显示分隔线，最后一组不画尾线。
已测范围为纵向短列表和纯文本选项。嵌套导航、范围选择、屏外选项自动滚动、
复杂自定义指示器和虚拟列表仍待验证。

## 下拉选择

[RDropdown](../examples/dropdowns/src/App.rv) 需要 `aria-label`，每个
ROption 的值应非空、唯一且不含空格。展开后焦点保留在按钮上，方向键
移动活动项，回车或空格选择，Escape 关闭。禁用项可成为活动项，不能选中。

[受控示例](../examples/dropdowns/src/Controlled.rv) 同时绑定
`:selected-options` 和显示文字 `:value`。初始化可使用
`:default-selected-options` 和 `:default-value`。监听 `@option-select`
接收当前操作的值和请求选中的值列表。实测键盘选择先关闭后发请求，
指针选择先发请求后关闭。另见[尺寸与外观](../examples/dropdowns/src/Styles.rv)。

[从选项派生文案](../examples/dropdowns/src/Selection.rv)时可省略 `value`。
在列表展开或按钮持焦时，更新选中键会读取匹配项的文字。父级接受新集合时，
若键可能与原值相同，递增 `:selection-revision`。拒绝请求时保持原值。
初次挂载可用 `default-value` 指定文字。失焦且列表关闭后，选项已卸载，
此时再更换选中集合会显示占位符。需要随改名、移除或外部更新同步文案时，
由父级绑定 `value`，其优先级高于派生文案。

默认最小宽度为 250px。在[窄设置栏](../examples/dropdowns/src/Narrow.rv)中，给外层容器设置宽度，给下拉框根元素设置 `min-width: 0` 和 `width: 100%`。例如将带有 `class="fit"` 和 `aria-label="语言"` 的 RDropdown 放入 `<div class="cell">`，配合下列局部样式。

```css
.cell { width: 108px; }
.cell > .fit { min-width: 0; width: 100%; }
```

长文本在箭头前省略。请将完整的显示文字传给 `value`，保留可访问值。展开列表独立定位，宽度为 250px。避免裁切整个字段或覆盖选项与标题内部的样式类。

多选、过滤、键入匹配、清除按钮、
受控展开、自定义渲染与长列表滚动尚未覆盖。

## 可编辑组合框

[RCombobox](../examples/comboboxes/src/App.rv) 默认通过文本框选择一项。
提供无障碍名称，每个 ROption 的值唯一且不含空格。用原生 `@input`
监听编辑，`@open-change` 接收展开状态，`@option-select` 接收选项值和选择请求。
键入文字时按标签前缀定位首个匹配项，保留完整列表。方向键可移动到禁用项，
回车只能选中可用项。Tab 可到达独立展开按钮，Shift+Tab 返回并全选输入内容。
列表关闭时按回车展开。用方向键移动后，空格可选中可用项。文本完整匹配时，
Tab 先确认选项再移到展开按钮。示例使用 `@input.capture` 在选择重置前读取编辑内容。
清空文字会请求空选择。默认情况下，按 Escape 放弃草稿。

[自由输入示例](../examples/comboboxes/src/Freeform.rv) 给组合框加上 `freeform`。
输入未匹配的文字，按 Escape、点击展开按钮关闭列表或移出整个控件，文字都会保留。
保留的文字不会成为新选项。要读出这段文字，请监听 `@input`。
用鼠标再次打开列表时，活动项按已有选择和 `disable-auto-focus` 决定。
例如，输入 `d` 后按 Escape，再点击展开按钮。禁用自动激活时没有活动项，
启用时首项 Amber 成为活动项，输入框仍显示 `d`。

在 Gallery 依次进入 Tabs、Lists and options、Color choices。类别选 Work，
按 Tab 进入颜色输入框，键入 d 并按回车，可看到 Denim label for Work。
该示例只对照 ASCII 文本的单列选项。受控自由输入、过滤、展开按钮名称本地化和长列表仍待验证。

单选框编辑期间，选项可能改名或被删除。结束编辑时，输入框根据当前选项
重新查找已提交键的标题。没有草稿时，改名保留原有显示文本。
在仓库根目录运行 `node tools/reference/combobox_selection_changes.cjs`，
再执行 `python -B tools/combobox_selection_changes.py $cli $renderer $reference`。
44 路共用一个宿主。离线批量复核时，在 `visual_recheck.py` 清单的 suite 中
填写 `combobox_selection_changes`、`comboboxes` 或 `combobox_multiple`。
每个宿主传入第一组参考目录，其余图像场景从原始配对记录读取。

### 多选与受控更新

[Multiple.rv](../examples/comboboxes/src/Multiple.rv) 用 `multiselect` 开启多选。
输入框显示搜索文字，选项行显示选中状态。选择可用项时清除草稿，列表保持展开。
按 Tab 移动焦点，不选中活动项。用 `:default-selected-options` 初始化本地选择，
或用 `:selected-options` 由父组件控制选中的键。组件先请求更新模型，再通过
`@option-select` 传出本次操作的键和建议的 `Vec<String>`。父组件决定保留哪些键。
用原生 `@input` 观察编辑。

在 Gallery 依次选择 Buttons → More actions → Choose recipients。
在独立的 Report recipients 页面试选 Ada、Ben 和 Drew。Coral 为禁用项。

[ControlledEdge.rv](../examples/comboboxes/src/ControlledEdge.rv) 同时绑定
`:selection-revision="selection_revision"`。当父组件接受新的选中集合且键可能相同时，
更新这个可选的 `i32` 版本号。拒绝请求或无关刷新时保持不变。仅比较 Rust 向量的值
无法识别等值替换。切回单选时，组件按文档顺序取首个匹配的标签。绑定的 `:value`
或编辑中的草稿优先显示。另一个属性 `options-revision` 跟踪可用选项集合的替换，
供自动激活首项时使用。

在 `tools/reference` 运行 `node combobox_multiple.cjs`，将生成的参考目录作为
`$reference`。在仓库根目录运行 `python -B tools/combobox_multiple.py $cli $renderer $reference`。
追加 `--recheck <原采集目录>` 可复算旧记录。参见[实测范围](parity.md#editable-multiple-selection)。

### 在动态选项中导航

[Navigation.rv](../examples/comboboxes/src/Navigation.rv) 为每个选项使用稳定的键。
设置 `disable-auto-focus` 后，未选中任何选项时不会自动激活首项。
列表展开且无活动项时，按上箭头或下箭头都会激活首项。
Page Up 和 Page Down 从活动项起最多移动十行，到达列表边界后停止。无活动项时，这两个键保持原状。

RCombobox 可用 `:input-tab-index="editor"` 和 `:expand-icon-tab-index="icon"`
分别设置输入框和展开按钮的 Tab 顺序。RDropdown 的 `:button-tab-index="editor"`
作用于触发按钮。0 表示按正常顺序参与导航，-1 表示跳过且仍可显式聚焦。
禁用控件始终跳过。参见 [Tabs.rv](../examples/comboboxes/src/Tabs.rv)。
在仓库根目录运行 `node tools/reference/picker_tabs.cjs`，再运行
`python tools/picker_tabs.py <cli> <renderer> <reference>`。
追加 `--recheck <capture>` 可复用四档采集记录。

更改共享样式前，在工作区根目录执行
`python -B tools/style_consumers.py crates/rufluent/src/combobox.css crates/rufluent/src/ROption.rv crates/rufluent/src/RListbox.rv`。
报告列出直接使用样式的组件、间接引用的库组件，以及按消费包分组的源码文件。
逐包执行 prepare，并验证受影响的视图和备用入口。例如 TagPicker 自有选项模板，
同时使用组合框的焦点样式。扫描覆盖显式组件标签、Rust 导入和外部样式引用。
运行时插槽组合、动态选择的视图和深层选择器仍需单独核对。

组合框和下拉框每个示例用一个宿主回放浅暗主题各 1×、2×。运行
`python -B tools/comboboxes.py <cli> <renderer> <reference>`，编辑或自由输入场景分别追加
`--editing` 或 `--freeform`。在 `tools/reference` 运行 `node comboboxes.cjs` 并使用相同的选项，
将三次输出目录依次记为 `$defaultRef`、`$editingRef`、`$freeformRef`。回到仓库根目录成组运行。

```powershell
python -B tools/comboboxes.py $cli $renderer $defaultRef --include editing $editingRef --include freeform $freeformRef
```

基础和编辑场景共用 App.rv 宿主，Freeform.rv 使用第二个宿主。命令按首次出现的顺序输出两个目录。
复核这批记录时，在原命令末尾追加 `--recheck $appRun --recheck $freeformRun`。
如果三种场景原先分别保存，改用 `--recheck $defaultRun --recheck $editingRun --recheck $freeformRun`。
两种复核都只读取已有截图和轨迹。

下拉框使用 `python tools/dropdowns.py <cli> <renderer> <reference>`，
受控或样式场景分别追加 `--controlled` 或 `--styles`。使用对应场景的浏览器参考目录。
命令会输出采集目录。保留原文件和路径，在同一条命令末尾追加
`--recheck <capture>` 即可离线复算图像和事件，无需启动宿主。
没有 capture.json 的旧记录需要重新采集一次。新输出目录中的 pairs.json
按帧列出可见 DOM 区域，report.json 的 emptyRegions 单独统计零面积矩形。
使用 `python tools/gallery_pixels.py --pairs <first/pairs.json> <second/pairs.json>`
即可将不同场景的新输出目录合成一份图集。渲染器参数只校验路径，需另记源码版本。

父组件更换选项集合但复用相同键的行时，可给 `RCombobox` 绑定
`:options-revision="revision"`。更换集合时更新父组件的 `i32` 版本号，无关刷新时保持不变。
若列表已展开、没有活动项且允许自动聚焦，组件会重新检查首项。静态列表可省略此属性。
示例见 `examples/comboboxes/src/Revision.rv`。

在 `tools/reference` 运行 `node combobox_revision.cjs`，将输出目录作为 `$reference`，
回到工作区根目录运行 `python -B tools/combobox_revision.py $cli $renderer $reference`。
追加 `--recheck <上次输出目录>` 可复用原始记录。

在 `tools/reference` 运行 `node combobox_navigation.cjs`，把输出目录作为 `$reference`，
再从项目根目录运行 `python -B tools/combobox_navigation.py $cli $renderer $reference`。
键盘测试区分未设置 `aria-activedescendant` 和选项移除后仍引用失效 ID 两种情况。
即使两边都没有可见的活动项，报告也会记录这项差异。
追加 `--recheck <原采集输出目录>` 可复核原矩阵并重新计算差异，无需启动宿主。
`absentVsUnresolved` 单列原生未设置引用而浏览器引用失效 ID 的次数，仍按严格差异判定失败。
旧记录若缺少哈希，则按保存的操作序列、解码状态和差异清单核对。

### 对照文字替换和选区

[Replacement.rv](../examples/comboboxes/src/Replacement.rv) 可比较组件自行保存文字与父级的三种处理方式。
Accept 接受输入，Reject 保留原值，Rewrite 统一改为 Denim。
History 记录输入和选择请求，Events 显示传到外层元素的 input 和 change。
Options 显示已挂载选项及其 `aria-selected`，包含无障碍树中未显示的选项。
Preedit 以 UTF-16 码元记录最近一次采样的组合输入选区。

在 `tools/reference` 运行 `node combobox_replacement.cjs`。
另用 `node combobox_replacement.cjs --stable-children` 录制复用选项数组的对照。
返回工作区根目录，将两次输出的目录分别作为 `$reference` 运行
`python -B tools/combobox_replacement.py $cli $renderer $reference`。
前缀无匹配时，两种录制的活动项可能不同，应保留各自的结果。
脚本比较组件和外层元素的日志，浏览器 document 事件仅用于诊断。

使用工作区渲染器时将 `$renderer` 设为 `git`。追加 `--case cursor` 可核对四档左右键移动光标时的活动项。
省略筛选参数时运行全部 37 条序列。离线复算使用原参数并追加 `--recheck <采集目录>`。
场景的 `hasPopup` 标记表示显式声明菜单。未设置该标记的可编辑组合框默认向 AccessKit 公开列表框。

[Activation.rv](../examples/comboboxes/src/Activation.rv) 分别检查输入框和展开按钮的按下与释放，
包括按住移出、移回后松开，以及回车、空格和 Escape 的按下与释放。
示例专用的 Ctrl+J 和 Ctrl+K 分别调用展开按钮和输入框的 DOM 点击方法。

在 `tools/reference` 运行 `node combobox_activation.cjs`。脚本保留全部采样记录。
若某档未能连续取得五张相同的截图，用 `node combobox_activation.cjs --retry $reference`
在新目录中重新录制失败的完整档位。将新目录的绝对路径赋给 `$reference`，
运行 `node combobox_activation.cjs --verify $reference`，然后返回仓库根目录执行
`python -B tools/combobox_activation.py $cli $renderer $reference`。
回放逐步比较组件历史、焦点、选区、无障碍选项、几何和截图。
浏览器 document 事件另外记录，用于排查差异。

交错操作示例见 [Interleave.rv](../examples/comboboxes/src/Interleave.rv)
和 [InterleaveDisabled.rv](../examples/comboboxes/src/InterleaveDisabled.rv)。
在 `tools/reference` 运行 `node combobox_interleave.cjs --composition` 可单独采集
预编辑、失焦、点击输入框和 Escape 的 10 条补充路径。将输出目录记为 `$reference`，
从工作区根目录执行 `python -B tools/combobox_interleave.py --composition $cli $renderer $reference`。
生成计划或复核记录时也要传 `--composition`。两个模式分别核对动作清单哈希，拒绝混用参考。

在 `tools/reference` 运行 `node combobox_interleave.cjs`，将输出目录记为 `$reference`。
从工作区根目录运行 `python -B tools/combobox_interleave.py --plan-only $reference` 核验录制的动作。
将 `--plan-only` 换成 `$cli $renderer` 可执行四档测试，也可以换成
`--trace $previous` 对相同输入和已有记录重新评分。

要检查 React 每次渲染重建选项对活动项的影响，在 `tools/reference` 运行
`node combobox_interleave.cjs --stable-children`，将输出目录记为 `$stable`。
从工作区根目录运行
`python -B tools/combobox_interleave.py --trace $previous --stable-reference $stable $reference`。
组合输入专项需为两条命令都加上 `--composition`。原始回放必须包含采集哈希。
两份参考须使用相同的动作、浏览器和选项标记。工具对同一份原生记录评分两次，
常规结果写入 `report.json`，复用选项的结果写入 `stable/report.json`。
任一对照有差异都会以非零状态退出。

使用常规和组合输入两份参考目录，可以检查首次帧回调是否过早读取了选项。

```text
python -B tools/combobox_timing.py <cli> <ruvis> <常规参考目录> <组合输入参考目录>
```

定向核查可追加 `--case general/held-editor`。多项可重复指定 `--case`，用 `general/名称` 或 `compose/名称` 精确对应各自步骤文件中的键。每项仍覆盖两种主题及两种倍率。复算时沿用同一选择。

工具在可编辑示例的隔离副本上增加一次 DOM 读取。一个宿主运行两种主题和两种倍率的 164 条路径。禁用示例仍在完整交错测试中。第二次读取使用原有 32 毫秒等待内的 1 毫秒定时器，检查已挂载选项与原始活动项引用，独立于可见的无障碍节点。原判定保持不变，`timing` 分列仅首次、仅第二次和两次都有差异的项目。首次失败不会被后一次读数抵消。追加 `--recheck <运行目录>` 可免编译复算。

Interleave 示例在父级记录输入、展开状态或选择变化时更新 `options-revision`，与 React 此时重建选项的行为对应。计时工具加 `--rebuild-options` 保留该绑定，默认从静态副本移除绑定。使用 `--recheck` 时保持采集模式一致，两种源码的哈希不同。

追加 `--stable-references <静态常规参考> <静态组合输入参考>`，可让同一份记录再与两份复用选项的浏览器采集比对。工具校验 React 源码和动作顺序，另写 `stable.json`。静态副本应查看 `stable.json`，更新选项的副本应查看 `report.json`。任一对照存在差异仍以非零状态退出。列表观察器按顺序比较选项节点，单独更换勾选图标或焦点环不会让首项重新获得焦点。

要验证两轮禁用和恢复，在 `tools/reference` 运行 `node combobox_toggle.cjs`，将这次输出目录记为 `$toggle`。
生成组件库和组合框示例后，从根目录运行
`python -B tools/combobox_toggle.py $cli $renderer $toggle`。
Ctrl+G 切换禁用状态，Ctrl+J 通过脚本点击箭头。检查两轮中按钮实例保持不变，
禁用时焦点跳过按钮，外层能捕获点击且列表保持关闭。恢复后通过实际焦点核对双向 Tab 顺序。

33 条路径区分按键、直插文字、预编辑与提交，以及指针激活和 DOM 点击。
脚本分别核对首次帧后读取和最终树中的活动项。缺少 DOM 字段、漏发点击、
点击的 `isTrusted` 标志不同会分别列出。最终 DOM 检查要求 CLI 同时提供
活动项的声明和实例号。这组测试不比较像素。

## 色板选择器

[RSwatchPicker](../examples/swatches/src/App.rv) 内放置 RColorSwatch
按钮。为分组和每个按钮指定无障碍名称，选项使用唯一值和 CSS 颜色。
默认正方形边长 28px，可选 `extra-small`、`small`、`medium`、`large`
及 `rounded`、`circular`，参见[尺寸示例](../examples/swatches/src/Sizes.rv)。
默认间距 4px，small 为 2px。

方向键移动焦点，空格或回车选择。监听 `@selection-change` 可获取请求的值和
颜色字符串。用 `default-selected-value` 初始化，或绑定 `selected-value`
控制选择结果。[网格示例](../examples/swatches/src/Grid.rv) 设置
`layout="grid"`，每行用 RSwatchPickerRow 包裹，Home 和 End 在当前行内移动。

在[逐项聚焦示例](../examples/swatches/src/Tab.rv)中，`focus-mode="tab"` 使 Tab 和 Shift+Tab 逐项访问可用色板，跳过禁用项。色板组保留方向键、Home 和 End 的默认行为。点击 Switch mode 可切回默认的方向键导航。

```powershell
Push-Location tools/reference
try {
    $capture = node swatch_tab.cjs
    if ($LASTEXITCODE) { throw 'Chrome' }
    $web = (Resolve-Path $capture[0]).Path
} finally { Pop-Location }
python -B tools/swatch_tab.py $cli $renderer $web
```

Gallery 中依次进入 Tabs、Lists and options、Color choices，选择强调色可查看名称与色值或图片来源。
选择 Bands，按 Add gold，再选择新增的 Gold。打开 Related examples，选择 Back to routing 返回列表。

[图案色板](../examples/swatches/src/Media.rv) 中的 RImageSwatch 使用
`src="./bands.svg"` 和 `value="Bands"`，选择事件携带选项值和图片来源。
使用随示例打包的本地图片，背景按 `cover` 等比裁切且不重复。
REmptySwatch 使用虚线边框，接收原生点击，保留当前选择。每个按钮都要有可访问名称。

[自定义主题示例](../examples/swatches/src/Brand.rv) 只在一个 RSwatchPicker 上设置 CSS 变量。
选中时和未选中悬停时使用 `--colorBrandStroke1`，已选中悬停时使用
`--colorCompoundBrandStrokeHover`，按下时使用 `--colorCompoundBrandStrokePressed`。
键盘焦点环使用 `--colorStrokeFocus2`，间隔使用 `--colorStrokeFocus1`。
禁用图标继承 `--colorNeutralForegroundInverted`，圆角形状读取 `--borderRadiusMedium`。
这些变量不改变选项的颜色值和图片来源。

已测含禁用按钮的单行导航和矩形受控网格。尚未验收不等长行、运行时移除
上次焦点项、强制颜色、自定义图标或边框色覆盖。

## 独立菜单的键盘焦点

[独立菜单列表](../examples/menus/src/ContentColumn.rv)会记住上次聚焦的命令或链接。
用 Tab 或 Shift+Tab 在列表间切换，返回时焦点回到上次停留的项。
该项被移除或隐藏后，按 Tab 从首项进入，按 Shift+Tab 从末项进入。
`RMenu` 弹层仍由触发器管理打开和关闭后的焦点。

## 菜单项标题

[菜单标题示例](../examples/menus/src/ContentColumn.rv)展示普通项、链接、复选项、
单选项和开关如何用 `#content` 指定标题。显式标题优先于默认插槽。
两者都缺省时不显示 `#subText`。只有图标的菜单项应提供 `aria-label`。
`#secondaryContent` 中的快捷键可独立显示。
[双向快捷键示例](../examples/menus/src/BidiShortcuts.rv)展示标题和快捷键分列换行。
局部方向决定快捷键列位于哪一侧，提供器方向决定列内文字的对齐方式。

## 菜单链接

[RMenuItemLink](../examples/menus/src/Links.rv) 在 RMenuList 内使用带
`href` 的锚点，支持方向键导航、回车激活及松开空格时激活。
禁用项可以通过方向键获得焦点，不能激活。示例中 Rename 的点击监听器
调用 `prevent_default()` 取消跳转，菜单仍然关闭。Gallery 在本地处理路由。
原生宿主公开链接目标，尚未验证外部浏览器跳转。

## 数据网格

用 [RDataGrid](../examples/datagrids/src/App.rv) 展示可逐格导航的文字数据，
并用 aria-label 命名网格。RDataGridHeader 和 RDataGridBody 分别包裹
RDataGridRow。表头使用 RDataGridHeaderCell，正文使用 RDataGridCell。
两个行组保留各自的语义，行索引跨组连续。文字单元格可以获得焦点，选择列由控件本身接收焦点。

Tab 进入网格，再按 Tab 离开。返回时保留上次聚焦的单元格。方向键在边界停止。
Home 和 End 在行内移动，按住 Ctrl 则跳到整个网格的首尾。可在消费端 CSS 中设定宽度。
正文单元格最小高度默认为 44px，[small](../examples/datagrids/src/Small.rv)
为 34px，[extra-small](../examples/datagrids/src/ExtraSmall.rv) 为 24px 并去掉行分隔线。

[网格排序示例](../examples/datagrids/src/SortFiles.rv)在 RDataGrid 上开启 `sortable`。
可排序的表头通过 `column` 指定列名，也可从最近的 RColumnIdContextProvider
继承 `value`。显式列名优先。没有列名或设为 `:sortable="false"` 的表头保持静态。
`aria-sort` 在列标题上，焦点落在内部原生按钮上。按 Enter、空格或点击按钮时，
新列先请求升序，再次操作则切换方向。可用 `#sortIcon` 替换当前排序图标。

用 `default-sort-column` 和 `default-sort-direction` 指定[初始排序](../examples/datagrids/src/SortInitial.rv)。
只要传入 `sort-column` 或 `sort-direction` 其中之一，这两个值就由父级控制。
父级可通过 `@update:sort-column` 和 `@update:sort-direction`
[接受更新](../examples/datagrids/src/SortAccepted.rv)，也可[保持固定顺序](../examples/datagrids/src/SortLocked.rv)。
`@sort-change` 单独通知请求的列名和方向，两个参数都是 Rust 字符串，方向为 `ascending` 或 `descending`。
网格管理表头指示器，父级按业务规则对记录排序，用稳定的键渲染各行。
启用选择时，按当前行序更新 `:items`。拒绝请求时，行序和受控值都保持原样。

[多选示例](../examples/datagrids/src/Multiple.rv)使用 `selection-mode="multiselect"`。
用 `:items` 按顺序传入行 ID。每个正文行都需要匹配的唯一 ID，优先用该行的 `row-id`，省略时读取最近的 `RTableRowIdContextProvider` 的 `value`。表头不继承行 ID。
每行首格使用 RDataGridSelectionCell，包括表头。用 `indicator-label` 分别命名控件。
在正文格上按空格或点击正文行可以切换选择，表头复选框负责全选和清空。
[单选示例](../examples/datagrids/src/Single.rv)使用 `selection-mode="single"`，保留首个空表头格。

`default-selected-items` 提供初值。[受控示例](../examples/datagrids/src/Controlled.rv)
绑定 `:selected-items`，通过 `@selection-change` 接收类型为 `Vec<String>` 的候选 ID 列表。
父组件保持绑定值即可拒绝请求。与 Fluent v9 一样，点击半选表头后若父组件拒绝，
勾选图案仍是横线，原生复选框则报告未选中，直到半选状态改变。

在 Gallery 的交付计划中，选中一行，再聚焦 Team 并按 Enter 排序。选中状态会随记录一起移动。
本轮覆盖矩形文字网格的单元格导航和排序。列宽调整、可编辑内容、
移除当前单元格后的焦点和虚拟行尚未覆盖。原生静态表格和排序表头见
[RTable](../examples/tables/src/Sort.rv)。

## 导航

[Hover.rv](../examples/nav/src/Hover.rv) 同时展示从左向右排列的中号按钮和从右向左排列的小号链接。
把指针从 Calendar 依次移到 Home、Apps 和 Settings，上一行的底色会淡出，新行的底色同时淡入。
两种动态效果偏好下都使用 100 毫秒线性过渡，选中标记停在 Home。
详见[分时对照方法](parity.md#navigation-row-hover-timing)。

参照[独立示例](../examples/nav/src/App.rv)，把 RNav 放入带有可访问名称的 HTML nav。
每个页面和分类使用唯一字符串值。RNavItem 默认生成按钮，href 非空时生成链接。
组件先转发 click，再请求选择。取消 click 可阻止选择。Tab 按文档顺序遍历可见项，
Enter 和空格激活当前项。示例使用本地片段，未验证外部跳转。

[分类示例](../examples/nav/src/Categories.rv)在 RNavCategory 中组合
RNavCategoryItem 和 RNavSubItemGroup。把 multiple 设为 false 可限制一次只展开一组。
收起后，分类标题会标出当前子页所在的分类。用 default-selected-value 和
default-open-categories 设置初值，也可分别绑定 selected-value、
selected-category-value 和 open-categories。

在[分类动效示例](../examples/nav/src/CategoryMotion.rv)中，按 Tab 后按 Enter 展开 Files，
再按 Enter 收起，随后按 Tab 移到 Projects。箭头旋转用时 150 毫秒。
在 RNavSubItemGroup 的默认插槽中直接排列 RNavSubItem。组内只测量第一行顶端到
末行底端的高度，额外的首尾内容不计入过渡高度。子项组在 200 毫秒内改变高度上限和透明度。展开结束后移除高度限制，
收起时立即停用子项，淡出结束后移除。启用减少动态效果后，两段过渡均缩短到 1 毫秒。

[受控示例](../examples/nav/src/Locked.rv)只记录 nav-item-select 与
nav-category-item-toggle 请求，保留父级传入值。要接受修改，可监听对应的更新事件。

[内联导航抽屉](../examples/nav/src/Drawer.rv)需要提供 aria-label 并绑定 open。
将导航项放在 RNavDrawerBody 中。上下方向键循环移动并跳过禁用项，Home 和 End
移到首尾。正文获得焦点后，Tab 进入页脚，反向 Tab 回到上次聚焦的正文项。
[逐项模式](../examples/nav/src/Tabbable.rv)保留每个可用项的 Tab 顺序。
当前示例固定打开默认宽度的内联抽屉。[方向示例](../examples/nav/src/DrawerDirection.rv)对照默认 260px 和显式 `size="small"` 的 320px 抽屉。`position="end"` 会改变分隔线所在边。在纵向弹性容器中，使用 RNavDivider 与可伸展的占位组合，分隔线本身不参与分配剩余空间。浮层导航和移除已聚焦项后的焦点恢复仍待验证。

### 应用入口和通知

[应用入口](../examples/nav/src/Apps.rv)用 RAppItem 表示按钮或本地链接，
用 RAppItemStatic 表示不可交互的标题。RHamburger 需要可描述用途的 aria-label。
[拆分导航项](../examples/nav/src/Split.rv)的主按钮选择页面。用 `action-label` 指定命令名称，用 `toggle-label` 指定[切换按钮](../examples/nav/src/SplitToggle.rv)名称。悬停或键盘聚焦会显示图标，可用 `#actionIcon` 和 `#toggleIcon` 分别替换。`@action-click` 和 `@toggle-click` 收到原始指针事件。取消切换按钮的点击可阻止选中状态更新。

[密度和方向示例](../examples/nav/src/SplitMotion.rv)展示了分类内主项从行首缩进 46px 的效果。次按钮宽度保持 28px，内边距随阅读方向切换。紧凑模式下顶部内边距从 9px 减至 5px。图标淡入淡出持续 150 毫秒，开启减少动画后缩短到 0.01 毫秒。行背景的过渡仍为 100 毫秒。

受控模式使用 `v-model:checked`，非受控模式可用 `:default-checked="true"` 指定初始选中。[双按钮示例](../examples/nav/src/SplitLife.rv)中，Tab 依次经过主项、命令和切换按钮。把切换按钮的名称设为 `None` 会将其卸载，恢复名称时按最新的默认值初始化。按钮保持挂载时，修改默认值会保留当前选择。菜单插槽暂未实现。

[独立 Toast](../examples/toast/src/App.rv)使用同一个网格排布图标、标题、操作、
正文、副标题和页脚。在 RToast 上提供 media 和 action 模板，在 RToastBody
上提供 subtitle。独立通知保持可见，直到消费方移除它。
在 Gallery 的 **Navigation → Open workspace tools** 中聚焦 Budget，
依次按 Tab 和空格来固定它。点击 Undo pin 可撤销并移除通知。

[内联通知](../examples/toast/src/Live.rv)将 RToaster 放在已定位的容器中。
给每个直接子元素 li 设置文档内唯一且稳定的 ID、tabindex 0 和标题、正文的引用。
用 items 按显示顺序传入 ID，用 assertive-items 指定紧急通知。消费方响应
dismiss(id) 和 dismiss-all 移除通知。用 RToastTrigger 包裹操作按钮，
点击未取消时会请求关闭。Delete 请求关闭当前项，Escape 请求关闭全部。

每组通知使用一个 `RToaster`。用 `position` 选择 `top-start`、`top`、
`top-end`、`bottom-start`、`bottom` 或默认的 `bottom-end`。
起始侧和结束侧跟随提供器方向，局部 `dir` 控制内容方向，居中位置保持不变。
在[通知位置示例](../examples/toast/src/Placement.rv)中按 Next 显示六组通知，
继续按可切换四种方向组合。通知按插槽顺序显示。若要让最新通知靠近边缘，
顶部通知插在组首，底部通知追加到组尾。

在 Gallery 依次进入 Tabs → Lists and options → Navigation → Open workspace tools，
点击 Refresh calendar，按两次 Tab 再按 Enter 关闭通知。

默认时长 3000 毫秒。[Timed](../examples/toast/src/Timed.rv)设置整组时长，
[Durations](../examples/toast/src/Durations.rv)为单项覆盖时长。负值表示常驻。
鼠标悬停或焦点在项内时暂停 CSS 动画。新通知使用新 ID，队列在布局后读取新增项，
焦点在组内时抑制新播报。当前支持从左到右布局的内联右下角定位。
同 ID 内容更新、窗口失焦暂停和跨容器的命令式控制器尚未覆盖。

### 树形导航

[嵌套树](../examples/tree/src/App.rv)中每个 RTreeItem 使用唯一的 value。
先放 RTreeItemLayout，再在分支下放子 RTree。分支声明 item-type="branch"。
用 default-open-items 设置初始展开项，也可以传 open-items 并在父组件
处理 open-change 请求。[人员树](../examples/tree/src/Persona.rv)
使用 RTreeItemPersonaLayout 的 media 和可选 description 插槽。

在[树形列表方向示例](../examples/tree/src/Direction.rv)中按 Reverse 切换提供器方向。
第一列继承方向，小尺寸列固定从左到右，末列固定从右到左。提供器决定缩进侧、
收起箭头朝向、人员行内边距、文字对齐方向和自动生成的头像缩写顺序。
显式指定的缩写保留原顺序。局部方向决定头像与文字的排列顺序。展开箭头始终向下。

Tab 返回上次聚焦项。上下键按可见顺序移动。左到右布局中，右键展开分支
或进入首个子项，左键收起分支或回到父项。右到左布局交换这两个方向。
Home 和 End 到达首尾，输入单个 ASCII 字母或数字会向后查找并绕回开头。

设置 selection-mode="single" 或 "multiselect" 并传入 checked-items。
空格激活原生选择控件，焦点保留在树项上。父组件通过 checked-change
接收值和勾选状态，通过 update:checked-items 接收勾选值列表。可对照
[接受请求](../examples/tree/src/Multiple.rv)和[拒绝请求](../examples/tree/src/Locked.rv)。
当前只处理布尔选择，未覆盖半选和级联选择。

[扁平树](../examples/tree/src/Flat.rv)把可见项按遍历顺序放在同一层。
非根项提供 parent-value。aria-level 和 aria-posinset 从 1 开始，
aria-setsize 表示同级总数。向 RFlatTree 传 open-items，在 open-change
中同时更新展开集合和可见行。

在 Gallery 依次选择 Tabs → Lists and options → Navigation →
Open workspace tree。展开 Team folder，移到 Meeting notes，再按左键返回。
收起 Team folder，按 Tab 移到 Offline folder 并展开。从 Tickets 按 Tab 进入
Project index 扁平树。按两次右键展开 Design files 并移到 Color palette，
按下键移到 Font samples。按两次左键返回父项并折叠。Project index 和
Workspace files 的分支使用相同的值，展开状态各自独立，书签仍保持展开。
从 Release notes 按 Tab 离开，再按 Shift+Tab 检查焦点是否回到该项。

## 颜色控件

从[颜色滑块示例](../examples/color-sliders/src/App.rv)开始，在
`RFluentProvider` 内组合控件。色相使用 0 到 360 度，饱和度、明度和不透明度
使用 0 到 1 的小数。不透明度默认为 1。`rufluent::hsv_rgb` 返回不含透明度的
CSS 十六进制颜色。

`RColorPicker` 监听范围输入框冒泡的 `input` 事件，通过
`color-change(channel: String, value: f64)` 通知父级。父级回写相应通道即可
接受更新，也可以像[受控示例](../examples/color-sliders/src/Locked.rv)一样保持原值。
组件通知与原生 `input` 和 `change` 事件分别处理。

- [独立滑块](../examples/color-sliders/src/Standalone.rv)通过 `default-hue`、
  `default-saturation` 和 `default-value` 初始化本地颜色，`color-change`
  依次传入色相、饱和度和明度。
- [竖向滑块](../examples/color-sliders/src/Vertical.rv)在各滑块上设置
  `vertical`，在选择器上设置 `row`。轨道可用 `shape="square"` 去掉圆角。
- [RAlphaSlider](../examples/color-sliders/src/Alpha.rv)调整不透明度。开启
  `transparency` 后，输入值增大时不透明度减小。`alpha-change` 在两种模式下
  均返回不透明度。离线示例只绘制渐变，不加载外部棋盘图。
- [RColorArea](../examples/color-sliders/src/Area.rv)从父级读取颜色。直接在
  选色区监听 `@color-change`，一次接收三个 HSV 值。通过 `saturation-label`
  和 `value-label` 分别命名两个输入框。左右键调饱和度，上下键调明度。
  下一次 Tab 导航会使用最近调整的轴。拖出边界时取通道极值。
  [拒绝更新示例](../examples/color-sliders/src/AreaLocked.rv)保留初始颜色。

Gallery 中依次打开 Tabs → Lists and options → Color choices → Mix a color，
调整四个通道，移入二维选色区，再用 Reset color 重置。

### 嵌套的独立树

用 [RTreeRootReset](../examples/tree/src/Reset.rv) 包住内层 RTree，让内树独立设置无障碍名称、
尺寸、展开项和选择状态。内树从第 1 层开始。每个根内的项值应唯一，
[不同根可复用项值](../examples/tree/src/Shared.rv)。两棵树共用一个顺序 Tab 停靠点。

事件仍会冒泡。在[双多选示例](../examples/tree/src/Both.rv)中，选择 Private 会先收起 Shared，
然后依次通知内树和外树的选择处理器。内树仍然可见。两个选中列表需要分别绑定和更新。
用 Both.rv 配合 reset-keys.json 和 reset-pointer.json 可重放键盘和指针操作。

### 调整表格列宽

将 `RTableResizeHandle` 放进列标题的 `#aside` 插槽。两者的 `:width`
绑定同一个整数，单位为 CSS 像素。在 `@resize` 里限制宽度并写回。
用带名称的按钮开启 `:active`，左右键每次调整 20 像素，按住 Shift
每次调整 5 像素。收到 `@finish` 时清除编辑状态并将焦点还给按钮。
Enter、空格和 Escape 均保留最新宽度。空闲时分隔符跳过 Tab，
仍有 16 像素宽的指针命中区。

参见 `examples/tables/src/Resize.rv` 和 `examples/tables/resize.json`。
示例对表格设置 `user-select: none`，避免拖动选中相邻文字。
在 Gallery 的 Notifications 页，打开 File commands 中的 Resize owner
即可试用。当前验证范围为从左到右布局。

同一页的 **File view** 工具栏可以调整 Recent files 的行密度和 File labels 的可见性。
用方向键移动焦点，按空格或 Enter 应用选中的行密度。Show labels 可以隐藏或恢复剩余的标签，
已经移除的标签不会重新出现。切换显隐时，工具栏位置和按钮焦点保持不变。
示例见 [Gallery](../apps/gallery/src/App.rv) 的 `file_options` 和 `change_file_options`。

### 多选标签

在 `RTagPickerControl` 中放入有名称的 `RTagPickerGroup`，用可删除的
`RTag` 显示已选项，再接 `RTagPickerInput` 或 `RTagPickerButton`。
控件和触发器使用相同的无障碍名称。在选择器的 `#list` 插槽内放入
`RTagPickerList`，每个 `RTagPickerOption` 与对应标签共用稳定且唯一的值。

把主标题放在 `RTagPickerOption` 的默认插槽中。`#media` 可放图片或头像，
`#secondaryContent` 用来显示说明。有说明时，头像跨两行居中。
可用 `aria-hidden="true"` 隐藏装饰性头像，避免读屏重复朗读。
前缀匹配只读取主标题。使用按钮触发时，按键请求选择后，若该选项仍在
列表中，则保持高亮。移除该项后，高亮移至剩余选项的第一项。
双向布局示例见 `examples/tag-picker/src/Details.rv`。

可在 `RTagPickerList` 上用公开令牌单独调整弹层色板、间距和文字大小，
见 [Palette.rv](../examples/tag-picker/src/Palette.rv)。
标题使用 `--fontSizeBase300` 和 `--lineHeightBase300`，说明使用
`--fontSizeBase200` 和 `--lineHeightBase200`。与 Fluent 的 TagPickerOption
一致，禁用项仍有悬停和按下样式，不能通过颜色判断是否可选。

由父组件渲染标签并决定哪些选项继续显示。受控时绑定 `:selected-options`，
在 `@option-select` 中接收本次变动的值和新的选项列表。写回第二个参数
即可接受变更，保留旧列表即可拒绝。输入文字会按前缀定位选项。
光标在开头且没有选区时，按左方向键进入最后一个标签。标签获焦后，
Delete 或 Backspace 只请求一次删除，并保留原按键事件的默认行为。
Enter 和空格通过按钮点击激活标签。焦点优先移到下一个可用标签，
没有后继时回到前一项，最后回到编辑框。父级仍可拒绝变更。

在 `Dismiss.rv` 中选择 One person 或 Three people。若要拒绝变更，
再选择 Keep selected。聚焦 People 后按左键进入标签，分别试用上述按键。
History 记录请求，Bubble 中的 D、U、C 分别表示按下、释放与点击，
X 和 Y 表示按下或释放事件已被取消。

[Replacement.rv](../examples/tag-picker/src/Replacement.rv) 记录选项请求、冒泡输入值和预编辑选区。
将焦点移到 People，输入 `b`，按上方向键，全选后再次输入 `b` 并按回车。
对比直接插入文字、输入法替换时选中的标签。另在列表闭合时直接插入 `b`，
分别检查回车前后的 DOM 选项身份和无障碍树中的活动项。

默认的文字替换测试有 26 条路径。在 `tools/reference` 执行
`node tag_replacement.cjs --space` 可额外采集 18 条路径，区分实体按键输入、
直接插入、列表导航、组合取消和禁用项。用下方同一条 Python 命令核对这次输出的目录。
示例的输入事件日志保留连续空格。

在 `tools/reference` 执行 `node tag_replacement.cjs`，将输出目录记为 `$reference`。
从工作区根目录执行 `python -B tools/tag_replacement.py $cli $renderer $reference`。
需要 CLI 树结果提供 `ariaActiveDescendant` 和 `ariaActiveDescendantId`，
分别读取声明的 HTML ID 与挂载实例号，包含隐藏列表里的目标。
`activeDescendant` 单独记录无障碍关系。CLI833 缺少前两个字段。
此脚本检查四档行为，布局和截图另用 `tools/tag_picker.py` 验证。

在工作区根目录运行 `python -B tools/tag_picker.py <cli> <ruvis> <reference> --tags`。
按参考组选择 `--tags`（默认）、`--button`、`--locked`、`--editing`、`--pointer`、`--caret` 或 `--press`。
在 `tools/reference` 运行 `node tag-picker.cjs --press`，分别记录指针按下和释放，以及悬停、聚焦和按压时的边框颜色。按压对照会将侧边和底边的直线部分与圆角分开检查。
要让五个 App.rv 场景共用一次宿主回放，在 tags 命令后追加 `--include editing <编辑参考> --include pointer <指针参考> --include caret <光标参考> --include press <按压参考>`。各场景仍分别验证主题和倍率的四种组合。离线复核时保持参数和顺序一致。button 和 locked 使用不同入口文件，分别运行。
对带有 `capture.json` 的原始采集目录，追加 `--recheck <原始采集目录>` 即可离线核对计划、轨迹、截图和浏览器记录，无需启动 CLI。
渲染器参数只校验路径，版本需另行记录。把各组输出的 `pairs.json` 一起交给 `tools/gallery_pixels.py --pairs` 合并复核局部区域。

独立示例见 `examples/tag-picker/src` 下的 `App.rv`、`Button.rv`、
`Locked.rv` 和 `Widths.rv`。配合 `examples/tag-picker/width.json` 可检查
改变控件宽度后重新打开的列表。

## 轮播

给外层设置宽度，向 `RCarousel` 传入可访问名称和正整数 `count`。
在视口内放置滑动容器。每张卡片和对应的导航按钮共用一个从零开始的索引。
分别为滑动容器、卡片和分页按钮命名。受控模式传入 `active-index` 并处理
`active-index-change`，非受控模式用 `default-active-index` 初始化。

在[独立示例](../examples/carousel/src/App.rv)中聚焦分页标签，
用左右方向键移动焦点，再按回车选择。同目录的 Circular、Images、
Locked 和 Autoplay 分别演示循环翻页、缩略图、拒绝切换与播放开关。
[Gallery 的 Review schedule 页面](../apps/gallery/src/App.rv) 在分页标签旁放置
`RCarouselAutoplayButton`，按钮位于轮播视口外。聚焦 **Play sessions** 后按空格开始，
每四秒切换一次。鼠标悬停在卡片上会暂停，移出后重新计时。聚焦播放按钮时按回车
即可停止。离开页面再返回时，首张卡片处于选中状态，自动播放关闭。

卡片默认占满轮播视口。在[不同宽度示例](../examples/carousel/src/Widths.rv)中，
每个 `RCarouselCard` 都设置了 `auto-size`，宽度由内容决定，上限为滑动容器的宽度。
在滑动容器上用 `gap` 设置间距。即使同时露出多张卡片，仍为每张卡片设置一个分页按钮。
按 **Switch** 切换方向，再调整窗口宽度，查看哪些卡片仍然可见。
滑动手势、过渡动画中间帧和自动分组尚未验证。

## 分步引导

在 `RTeachingPopover` 上设置对话框名称并提供触发器内容。
[基础示例](../examples/teaching/src/App.rv)的主操作保持弹层打开，次操作先关闭弹层再通知调用方。
用 Tab 和 Shift+Tab 在操作间循环，按 Escape 回到触发器。
Steps 和 Count 示例按展示顺序声明卡片值，在轮播上监听 `value-change` 和 `finish`。
非受控引导重新打开时回到初始页。

## 自适应命令栏

将[命令栏](../examples/overflow/src/App.rv)放进尺寸明确的容器。每个直接子项使用稳定且唯一的标识。
固定项保持可见，优先级高的项较晚收起。分隔线与命令共用分组标识，最后一项收起后分隔线也会隐藏。
默认预留 10 个 CSS 像素。`more` 事件按源码顺序提供隐藏项的标识，由消费方呈现对应操作。
在宽度不变时对带键的项重排，请加入 `ROverflowReorderObserver`。
纵向模式使用 `overflow-axis="vertical"` 并明确设置父容器高度。隐藏项复用最近一次非零测量值。

## 上下文

[嵌套示例](../examples/providers/src/App.rv)向后代提供尺寸、形状等默认值。
三个提供者都只有一个默认插槽，不增加包装元素。内层替换外层上下文，随后同级元素恢复使用外层值。
有多个子项时，应把样式和 DOM 监听器直接绑定在实际控件上。

在[表格示例](../examples/tables/src/Contexts.rv)中，尺寸提供者放在表格内部以覆盖默认密度。
表头上下文用空字符串标记标题行。[单元格](../examples/tables/src/RecordValue.rv)
通过注入的字符串 `table_row_id` 和 `column_id` 查找数据。
这些提供者不会在原生表格元素之间增加包装层。

[表单示例](../examples/providers/src/Form.rv)由应用提供标题和提示元素，
再把它们的 ID 传给 `RFieldContextProvider`。每个输入框需要独立的控件 ID。
当父容器不拉伸输入框时，输入框按字体度量确定固有宽度。可显式设置宽度约束布局。

`RRadioGroupProvider` 的 `value` 用于受控选择，`default-value` 只设置初值。
请为独立组使用不同的 HTML 名称。[嵌套示例](../examples/providers/src/Default.rv)
在三组中重复使用相同选项值，每次只更新接收变更的组。
需要有可访问名称的分组和更新事件时使用 `RRadioGroup`。

[导航上下文](../examples/providers/src/Navigation.rv)向后代传递密度、选择和展开状态。
示例由应用更新这些值。常规条目选择请使用 `RNav`。
自定义内容可从 `RNavCategoryItemProvider` 注入 `nav_category_item_open`，
见[分类状态](../examples/providers/src/CategoryStatus.rv)。

[评分项](../examples/providers/src/Stars.rv)从 1 开始编号。
只读模式下 1.5 分填充一颗半星，紧凑模式填满传入的每颗星。
交互模式需要设置 `interactive` 和共用的名称。步长 0.5 时每颗星有两个单选项。
预览值只改变填充，单选状态仍由已提交的值决定。

## 无包装层的控件组合

[标签页和色板](../examples/providers/src/Options.rv)用上下文提供受控值。
此例中每个启用的按钮均可通过 Tab 到达。需要方向键管理焦点时请使用
`RTabList` 或 `RSwatchPicker`。[折叠面板](../examples/providers/src/Sections.rv)
由应用接收委托事件并决定展开项。[标题](../examples/providers/src/Labels.rv)
在同一次渲染中更新分组的引用和标题 ID。

## Portal

[挂载示例](../examples/providers/src/Portal.rv)把内容放到裁剪区域外的稳定目标。
在 `RPortalMountNodeProvider` 上用 `value` 提供 `#id`，或用 `RPortal` 的
`mount-node` 覆盖它。默认目标为 `body`，目标可在同次渲染中稍后出现。
默认挂载层使用绝对定位，显式目标使用不占布局空间的包装层。
注入仍沿声明端传递，Tab 顺序和 DOM 冒泡跟随实际目标。
需要避免目标再次响应点击时，在组件事件接收端停止冒泡。
在默认和显式包装层之间切换可能重新挂载插槽。

## 上下文与列表过渡

[Presence 示例](../examples/providers/src/Presence.rv)在父级保存一个
`rufluent::presence::PresenceGroup<T>`。调用 `update` 时传入唯一字符串键和新值。
出现重复键时会返回该键，保留之前的列表。用 `v-for` 和 `:key` 渲染含退出项的序列，
把可见项和新进入项传给 `RPresenceGroup`。默认插槽不产生布局盒。
[子项](../examples/providers/src/PresenceItem.rv)通过注入读取这两个列表。

开始退出时克隆当次的退出令牌，动画结束时用原令牌调用 `finish` 并刷新键列表。
延迟回调中按名字重新取令牌可能误删后来出现的项。重复完成、同键重入或整组重挂后，
旧令牌都会失效。示例手动触发完成回调，便于稳定比较截图。

[Sender](../examples/providers/src/Sender.rv) 在 Rust 事件处理器中向最近的公告目标
派发消息。当前处理器释放状态借用后才会派发。直接模式逐条提交给宿主。
[批量模式](../examples/providers/src/Announce.rv)在帧后首次发送，之后每隔 500 毫秒
处理待发消息。原生测试可读取最后一条消息、紧急程度和序号，无法还原同帧内所有消息，
也无法证明读屏软件实际朗读。

[Identity 示例](../examples/providers/src/Identity.rv)展示局部 ID 前缀、显式控件 ID、
渲染器标识与初次渲染标志。子项挂载时可读到初始值，CLI 首次快照可能已进入就绪状态。
此测试不涉及服务端 HTML 水合或浏览器样式表缓存。

可分别查看[菜单](../examples/providers/src/MenuScopes.rv)、
[网格](../examples/providers/src/GridScopes.rv)、
[树](../examples/providers/src/TreeScopes.rv)、
[列表框](../examples/providers/src/BoxScopes.rv)和
[轮播](../examples/providers/src/Pages.rv)的独立用法。
示例由父级管理选择和导航状态，各上下文的实测范围见[对照记录](parity.md)。

[BoxValues](../examples/providers/src/BoxValues.rv) 展示如何在自定义子项中读取
[组合框上下文](../examples/providers/src/BoxValueLine.rv)。按 Tab、Enter 切换外层值，
再点击按钮还原。内层未指定的属性使用自身默认值，退出内层后再次读取外层值。
配套的 [16 步脚本](../examples/providers/BoxValues.json) 只核查上下文传递。
若要让选项显示选中状态，请按 BoxScopes 示例向 RListboxProvider 传入选中值。

## 回放上下文对照

[组件目录](catalog.json)中的 `templateReferences` 按独立示例、Gallery、库内组合
列出模板直接使用的标签。修改模板后运行 `python -B tools/catalog.py --check`。
[ReviewPages](../examples/providers/src/ReviewPages.rv) 演示了如何直接组合翻页按钮、
菜单和限制键盘焦点范围的帮助浮层。

先安装固定版本的参考依赖，用同一套 CLI 和渲染器为组件库、providers 和 popovers
生成宿主。以下命令在项目根目录执行。最后一步将 `$report` 设为前一步输出目录中的
`report.json` 路径。

```powershell
& $cli test -p rufluent-providers examples/providers/src/ReviewPages.rv --engine native --ruvis-path $renderer --scenario examples/providers/ReviewPages.json
python -B tools/context_suite.py $cli $renderer --case presence_group --case announce
python -B tools/context_suite.py $cli $renderer --replay $report
```

去掉两个场景筛选参数可运行全部上下文对照。采集时记录参考目录和所有 JSON、PNG 的哈希。
回放前核对文件清单与内容。请在 `target/rust` 中保留报告引用的参考目录。
各组原生日志中有独立报告的路径。某组失败后继续执行其余组，最终返回非零退出码。

## 弹层关闭后的焦点

先生成组件库和 `rufluent-dialogs`。在工作区根目录执行下列命令。
录制时打印的目录相对于 `tools/reference`，执行最后一行前将该目录的绝对路径赋给 `$recording`。

```powershell
Push-Location tools/reference
node dialog_control.cjs --trailing
Pop-Location
python -B tools/dialog_control.py $cli $renderer $recording --trailing
```

新增两条路径在 Allow 之后放置 Next，末尾再放置禁用按钮。首次关闭时没有还焦对象，
Tab 和 Shift+Tab 都应落到 Next。随后 Shift+Tab 应移到 Allow。
通过 Open 再次打开后按 Escape，焦点应回到 Open。原六条路径也会一起执行。

如需用同一份录制对比不同构建，另生成 `rufluent-avatar-groups` 和 `rufluent-drawers`。
将 `$report` 设为第一条命令输出目录内的 `report.json`。失败场景也会保留，方便修复后回放。
录制时去掉两个 `--case` 参数即可覆盖普通和警告对话框、抽屉双向导航和全部四个头像场景。
每个场景独立保留浏览器日志、参考文件哈希和原生结果。

```powershell
python -B tools/dismissal_suite.py $cli $renderer --case avatar-reverse --case control
python -B tools/dismissal_suite.py $cli $renderer --replay $report
```

## 表单边框与键盘焦点线

`examples/fields/src/FocusLines.rv` 在同一个宿主中展示输入框、搜索框、数字输入框、单选框、组合框和文本域。先在 `tools/reference` 运行所选行的浏览器命令。已有同版本参考时直接复用，保留每帧连续五次采样的摘要。在仓库根目录把 `$cli` 指向匹配的 Ruvue 可执行文件，`$ref` 指向该组参考目录。

| 场景 | Chromium 对照 | Rust 消费验证 |
| --- | --- | --- |
| 键盘移动后的静止状态 | `node focus_lines.cjs` | `python -B tools/focus_lines.py $cli git $ref` |
| 焦点线进出 | `node focus_lines.cjs --motion` | `python -B tools/focus_motion.py $cli git $ref` |
| 持焦后悬停、按下、释放并移出 | `node focus_lines.cjs --pointer` | `python -B tools/focus_pointer.py $cli git $ref` |
| 无焦点悬停、移出 | `node focus_lines.cjs --hover` | `python -B tools/focus_pointer.py $cli git $ref --hover` |

指针两组分别核对焦点与字段边界，在每个字段的上沿和最下两行取平色样本。区域像素同时覆盖字段、底边及整个视口。持焦组跳过系统选择弹窗和同一组合框第二次按下。追加 `--recheck $capture` 可使用首次输出目录离线复算，保留原始跟踪和截图。

## 输入法预编辑期间的键盘事件

先准备 rufluent 和 rufluent-events 两个包，再从工作区根目录执行。
离线 Chrome 录制 Name 单行输入框和 Memo 多行编辑器。Rust 用例检查按下与释放时
外层控件和表单收到的事件。Memo 在预编辑期间阻止方向键的默认行为后，表单能读到
取消标志。输入法仍负责预编辑和提交。本用例注入组合输入，未覆盖系统候选窗。

```powershell
Push-Location tools/reference
try { $capture = node editing_keys.cjs; if ($LASTEXITCODE) { throw 'Chrome' }; $web = (Resolve-Path $capture).Path }
finally { Pop-Location }
python -B tools/editing_keys.py $cli $renderer $web
```

### 组合输入期间的受控回写

沿用上面的两个包。此项独立检查 Name、Memo 和 Rejected 在选中、两次预编辑、
提交和 Tab 移焦时的状态。与 React 逐项对照焦点、显示文字和完整事件顺序，
另行检查 Rust 模型。Name 和 Memo 应在提交时更新。Rejected 应保留 Base，
只收到一次更新请求，移焦时不重试。浏览器对照仍有差异时命令返回非零退出码。

```powershell
Push-Location tools/reference
try { $capture = node ime_feedback.cjs; if ($LASTEXITCODE) { throw 'Chrome' }; $web = (Resolve-Path $capture).Path }
finally { Pop-Location }
python -B tools/ime_feedback.py $cli $renderer $web
```

### 显式写回编辑框

[Feedback](../examples/events/src/Feedback.rv) 中的父组件在每次拒绝 `input` 时写回固定字符串。[ValueWrite](../examples/events/src/ValueWrite.rv) 还演示同值回写、仅拒绝预编辑和替换为含表情符号的内容。读取事件快照用 `event.target().value`。在实时元素上调用 `node.value()` 和 `node.selection()` 可获得最新文字和 UTF-16 选区。

在 CLI825 与 Ruvis a600e11 中，`node.set_value(&text)` 返回宿主是否接受本次写入。规范化后的同值回写保留选区和组合状态，异值回写结束预编辑并将光标折叠至末尾。单独的脚本写入不触发输入或变更事件。密码框、已卸载元素，以及 `beforeinput`、`compositionstart`、`compositionupdate` 期间的同一目标均拒绝写入。共享模型回归还检查单行框显示时去掉换行，多行框与原模型保留换行。

```powershell
Push-Location tools/reference
try { $capture = node ime_write.cjs
    if ($LASTEXITCODE) { throw 'Chrome' }
    $web = (Resolve-Path $capture).Path
} finally { Pop-Location }
python -B tools/ime_write.py $cli $renderer $web
python -B tools/ime_shared.py $cli $renderer
```

### Gallery 字体页

先准备 rufluent 和 rufluent-gallery。此项打开 Typography，在浅色和深色主题的
两个倍率下分别测量 17 个命名预设和默认 Text。字号、字重、行高逐一对照离线
React 录制值。各样本框应位于 880 × 640 视口内，彼此不重叠，框高与参考相差
不超过一个 CSS 像素。独立字体示例继续执行自己的像素对照。

```powershell
Push-Location tools/reference
try { $capture = node typography.cjs; if ($LASTEXITCODE) { throw 'Chrome' }; $web = (Resolve-Path $capture).Path }
finally { Pop-Location }
python -B tools/gallery_typography.py $cli $renderer $web
```

### 消息条的退出和重入

参见[消息条示例](../examples/messages/src/App.rv)。关闭时先保留消息条，
绑定 `:exiting="closing"`，等收到无参数的 `@exited` 再移除。仅消息条自身
的退出动画会发送此通知。退出完成前点击 Retry 可以清除标志，取消移除。
直接用 `v-if` 移除会立即卸载插槽，无法播放退出动画。对于带键列表，可用
`rufluent::presence::PresenceGroup` 保存待移除行，收到通知后将对应的退出令牌
交给 `finish`。

默认只播放退出动画。需要滑入并淡入时，使用 `<RMessageBarGroup animate="both">`，
为新增或重新进入的消息条设置 `:appearing`。初始行无需设置。退出时长为
250 毫秒，启用减少动画时为 1 毫秒。执行以下检查前先准备 rufluent 和
rufluent-messages。脚本还会核对退出完成前重试是否保留了原来的标题关联。

```powershell
Push-Location tools/reference
try { $capture = node message_motion.cjs; if ($LASTEXITCODE) { throw 'Chrome' }; $web = (Resolve-Path $capture).Path }
finally { Pop-Location }
python -B tools/message_motion.py $cli $renderer $web
```

需要检查动画中间位置时，给上面的 Node 和 Python 命令都加上 `--extended`。
在完整的 250 毫秒动画中增加 50、125、150 和 200 毫秒采样，中断关闭的时刻仍为 100 毫秒。
使用这个选项时请重新生成参考。扩展后的 200 个状态分别要求浏览器连续五帧一致，
沿用原 136 个状态的门槛。

### 标签组操作焦点

在 `RTagGroup` 中可以分别禁用主按钮和移除按钮。发出移除请求时，标签组先寻找后一个可用操作。如果后面没有可用操作，就向前查找，并跳过当前交互标签内的按钮。
`examples/tags/src/Actions.rv` 保留收到移除请求的标签，方便重复检查焦点回退。
在 tools/reference 下运行 `node tag_actions.cjs`，将输出目录的绝对路径设为 `$capture`，再回到工作区根目录执行 `python -B tools/tag_actions.py $cli $renderer $capture`。

## 公告布局

在 `tools/reference` 运行 `node announcement_layout.cjs`，将输出目录的绝对路径赋给
`$ref`。从工作区运行 `python -B tools/announcement_layout.py $cli $renderer $ref`。
浅暗主题和 1×、2× 四档各采 12 态，每张图同时检查视口、容器、按钮和可见消息。
每个区域中通道差超过 8 的像素最多占 1%，边界允许偏差 1 CSS 像素，按钮纯色采样点
允许通道差 1。追加 `--recheck $capture` 并指定原生采集目录可免编译复算历史结果。
验证新构建需要重新采集。公告队列另用 `tools/announcements.py` 检查。

## Gallery 局部复核

每版执行一次 `python -B tools/gallery.py $cli $renderer --matrix --regions`，
在每次截图前保存节点树。将四份 `*.regions.json` 与 PNG 和报告放在一起。
使用 `python -B tools/gallery_pixels.py --desktop $before $after --regions`
离线复算。查看器和 `regions.csv` 同时保留移动前后的位置。各区域向外扩展
4 个 CSS 像素并裁到视口内，桌面版之间的任何 RGB 变化都会标记。
区域可能重叠，总量以整图为准。节点编号只在本次采集中有效，跨版本同号不能证明身份相同。

## Gallery 日程页消息

安装锁定的浏览器参考依赖后，在 `tools/reference` 运行 `node gallery_body.cjs`，
将输出目录保存为 `$web`。将启用 `--matrix --regions` 的 Gallery 采集目录保存为
`$gallery`。在工作区运行 `python -B tools/gallery_body.py $web $gallery`，
复用已有截图和节点树，无需重新编译宿主。

每档参考图同时包含空消息和有文字的 Fluent Body1。按准备按钮左边界和 More 2
底边定位，检查四种日程页状态的下方区域，保留操作按钮的真实位置。
596 × 116 CSS 像素的整条区域、消息栏和两个操作按钮分别检查，通道差超过 8 的
像素最多占 1%，按钮边界允许偏差 1 CSS 像素。区域可能重叠，需分别记录受影响帧和
断言数量。该专项不覆盖轮播、教学弹层或溢出按钮本身。

## 复用 Gallery 截图对照 React

在 `tools/reference` 运行 `node gallery-controls.cjs` 采集 React 合并页。在仓库根目录运行 `python -B tools/gallery_controls.py <gallery> <reference>`，分别传入 `gallery.py --matrix --regions` 的输出目录和浏览器采集目录。打开输出的 `index.html` 查看两侧原图的局部区域。此步骤无需编译原生宿主。

在两条命令后都加上 `--actions` 可同时检查按钮合并页。四档共检查 41 个 Gallery 视图中的 380 个局部区域。参考页使用键盘焦点、小数像素起点、Teams 预览主题和真实 OverlayDrawer 页脚。复用原生画面，沿用相同门槛。检查范围仅限指定控件。

在相同参考目录运行 `node gallery-groups.cjs`，再在仓库根目录运行 `python -B tools/gallery_controls.py <gallery> <groups-reference> --groups`。两组标签页、手风琴和三棵树共用一张参考页。除组内像素外，检查子项位置、无障碍名称、选中、展开、禁用与焦点。第一棵树按 Gallery 的相同局部坐标点击展开，后续键盘导航保留指针悬停。

### 复用现有截图检查全部 Gallery 视图

在 `tools/reference` 使用锁定版本的 React 依赖和 Chrome 运行以下命令，各自会输出参考目录。

```sh
node gallery-controls.cjs --actions
node gallery-groups.cjs
node gallery-panels.cjs
```

回到仓库根目录，先传入 `tools/gallery.py --matrix --regions` 生成的 Gallery 目录，再依次传入上述三个目录。

```sh
python -B tools/gallery_review.py <gallery> <controls> <groups> <panels>
```

总览复用两种主题和两种倍率的已有截图，无需编译宿主。57 个视图共检查 484 个局部区域。打开输出目录中的 `index.html`，可按视图、倍率、主题或是否超限筛选。原图使用相对链接，需保留同级源目录。有差异超过既定门槛时会生成报告并返回非零退出码。证据缺失或不一致会中止检查。

仅复核最后一组可执行 `python -B tools/gallery_controls.py <gallery> <panels> --panels`。44 个区域包含数字输入、导航、通知、数据表、切换主题按钮、对话框操作区与教学浮层。数据表通过键盘选中末行，采集时按 Gallery 实际状态隐藏导航。日历通知显式省略图标。文件夹抽屉等待入场动画完成，绘制与布局边界相差不得超过 1 个 CSS 像素。结论限于抽样区域和所记录的属性，不代表 React 整页或所有交互均已对齐。

每档主题与倍率用 7 个浏览器状态覆盖 Gallery 的 18 个视图、31 个控件位置。合并页使用对应的控件宽度或父容器约束。搜索框所在容器宽 546px，Fluent 的三种 SearchBox 尺寸均限制最大宽度为 468px。不同焦点状态分别采集。每张浏览器图需要连续五次哈希一致。对照使用原分辨率并保留 4 CSS 像素外边距，检查局部几何、焦点、值、浏览器角色与名称、三个平色采样点及 1% 像素门槛。尺寸不匹配时计失败并跳过像素相减。事件顺序、原生字体度量和完整无障碍树另做专项检查。

### Gallery 侧栏

在 `tools/reference` 下运行 `node gallery-rail.cjs`，采集 Fluent React 侧栏。然后在仓库根目录运行 `python -B tools/gallery_rail.py <gallery> <rail>`，依次传入带 `--regions` 的 Gallery 矩阵目录和浏览器采集目录。这项独立检查保留原有 484 项控件检查。

同一次回放会把 220 × 640 CSS 像素侧栏的剩余区域写入 `gaps.json`。每个 React 区域向外扩展 4 CSS 像素，再从侧栏扣除这 13 个区域的并集。纯色背景只要有一个像素的通道差超过 1 就失败。对话框和气泡弹层的阴影会覆盖部分侧栏，这两类画面的间隙检查单独统计差值超过 1 的像素，任何一个像素超过 8 即失败。原控件区域和描边门槛保持不变。 使用 `python -B tools/gallery_rail_test.py <gallery> <rail>` 验证间隙阈值。

每档使用 13 张稳定浏览器截图。每张 Gallery 原图同时检查标题、说明和 11 个按钮，保留浮层、对话框和抽屉遮挡的区域。检查键盘焦点、名称、禁用状态、位置和像素。非模态场景还核对按钮的无障碍可见性，完整无障碍树需另验。阴影下的固定描边采样点沿用原门槛。焦点按钮可能最后绘制，因此按纵向位置匹配。输出目录的 `index.html` 按参考状态和相同侧栏图像分组，可打开每张完整原图。`report.json` 保留全部 2,964 项结果。检查完成后，有超限项时退出码非零。

### 菜单文字图层

在 `tools/reference` 下运行 `node menus.cjs --persist-choices --trace-layers`，用 Chrome 采集四档参考，跟踪文件需要数百 MB 空间。用原 `tools/menus.py` 的 `--persist-choices` 模式对照该参考。回到仓库根目录，运行 `python -B tools/menu_layers.py <原生目录> <参考目录>`。打开输出目录的 `index.html` 即可在原图上查看文字局部。脚本按时间、图层编号和基线顺序关联单行菜单文字与 Chrome 合成器快照，复核原有区域读数并保留菜单失败。LCD 文字许可和非灰像素数仅用于诊断。Chrome 跟踪字段可能随版本变化。

### 成组复核菜单旧记录

在 Rufluent 根目录把 `$index` 设为封存的版本 1 菜单清单，`$pin` 设为该清单的可信 SHA-256 摘要，`$cli` 设为当时记录的 CLI 路径。使用锁定的 Git 来源时将 `$renderer` 设为 `git`，使用本地来源时填入原路径。第一条命令复核清单内所有组，第二条只复核选中的三组。

```powershell
python -B tools/menu_batch.py $cli $renderer --recheck $index --sha256 $pin
python -B tools/menu_batch.py $cli $renderer --recheck $index --sha256 $pin --include app nested persist-choices
```

单个 Python 进程复用原评分代码，核对主操作与辅助操作、浏览器采样、单图内各区域及历史报告。复核时只读取 CLI 文件计算摘要。清单须记录当前 Ruvis 提交号，收录每个矩阵的 `ruvis-pin*.json` 和每份附加树的 `.pin.json`、`.sha256` 文件，供离线核对宿主和轨迹。请保留原示例、工具和归档文件。每次运行都会新建 `target/rust/menu-batch-*/report.json`。退出码 0 表示所选组都通过，1 表示复现了原有差异，2 表示输入无效或结果发生变化。遇到无效记录时会单列相应组，继续复核其余组。

### 数字输入框的精度和更新请求

[示例](../examples/spins/src/Bindings.rv)在同一页放置九个编辑器。精度决定显示文字，是否发送数值更新请求则取决于原始绑定值。例如，数值为 1.25，精度为 0，下限为 1。此时显示 1。按 Home 仍会请求 1。如果父组件接受并回写 1，再按 Home 就不会重复请求。如果父组件保留 1.25 或写回 1.375，再按 Home 仍会请求 1。使用 `text-commit` 时，编辑后按 Enter 或离开编辑框会按原始文本判断是否提交。

在 `tools/reference` 运行 `node spin_bindings.cjs`，把输出路径解析成绝对路径并记为 `$bindingsWeb`。回到仓库根目录，第一条命令采集四档。第二条命令在同一进程复核两版原始记录。第三条还会核对对应的 Precision 记录。每版两份记录应来自同一个工作区，顺序需要一致。

```powershell
python -B tools/spin_bindings.py $cli $renderer $bindingsWeb
python -B tools/spin_bindings.py $cli $renderer $bindingsWeb --recheck $old --recheck $new
python -B tools/spin_bindings.py $cli $renderer $bindingsWeb --recheck $old --recheck $new --precision-reference $precisionWeb --precision-recheck $oldPrecision --precision-recheck $newPrecision
```

只要旧结果仍有差异，批量复核就保留退出码 1。输入不全、原件校验失败或本次结果与归档不符时返回 2。单独保存的场景回执仅校验渲染器路径，复现版本还需保留构建清单。
