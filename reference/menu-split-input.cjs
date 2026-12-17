// Deliver pointer input directly to Slint on an inactive Windows desktop.
// OS mouse tracking would otherwise send a leave event after a synthetic move.
const path = require('node:path');
const fs = require('node:fs');
const { json } = require('../tools/utf8.cjs');
process.env.SLINT_BACKEND = 'winit-skia-software';
const slint = require('slint-ui');
const dir = path.resolve(__dirname, '../.local/menu-split',(process.env.MENU_SPLIT_SCALE||'100')+(process.env.MENU_MULTILINE==='1'?'-multi':''));
const { dark, rtl, disabled, multiline, id } = json(path.join(dir, 'state.json'));
const steps = json(path.join(dir, 'tests.json'))[id].steps;
const { SplitExample } = slint.loadFile(path.resolve(__dirname, '../gallery/only-menu-split.slint'), {style:'fluent',quiet:true});
const ui = new SplitExample({dark, rtl, disabled, multiline:!!multiline});
const marker = path.join(dir, 'pointer-' + process.argv[2]);
let index = steps.findIndex(step => step.target);
ui.show();
slint.runEventLoop({quitOnLastWindowClosed:true});
setInterval(() => {
    if (index < 0 || !fs.existsSync(marker + '.' + index)) return;
    const {key, target:[x,y]} = steps[index];
    const type = {move:'pointer-moved',down:'pointer-pressed',up:'pointer-released'}[key];
    ui.window.dispatchEvent({type, position:{x,y}, button:'left'});
    fs.writeFileSync(marker + '.' + index + '.ack', '');
    index = steps.findIndex((step, i) => i > index && step.target);
}, 8);
