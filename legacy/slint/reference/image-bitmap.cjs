// Rebuild from the live Gallery on every replay. Exercise inherited direction
// and theme in the bitmap pass, and the explicit properties in the SVG pass.
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const compile=require('../tools/provider.cjs');
const alpha=process.argv.includes('--alpha');
const scale=Number(process.env.SLINT_SCALE_FACTOR||1);
const dir=path.resolve(__dirname,(alpha?'../.local/image-alpha':'../.local/image')+(scale===1?'':'-'+Math.round(scale*100)));
fs.mkdirSync(dir,{recursive:true});
const template=fs.readFileSync(path.resolve(__dirname,'../gallery/only-image.slint'),'utf8');
let source=template.replaceAll('"../base/','"../../base/').replaceAll('"../tokens/','"../../tokens/')
 .replace('landscape.svg','landscape.png').replace('svg-meet: true;','')
 .replace('rtl: root.rtl; theme-index: root.scheme;','')
 .replace('    for mode','    RFluentProvider { theme-index: root.scheme; rtl: root.rtl;\n    for mode')
 .replace(/}\s*$/, '    }\n}\n');
if(alpha)source=source.replace('    for mode',`    for j in 20: Rectangle {
        x: j*42px; y: 0px; width: 42px; height: 708px;
        background: mod(j,2)==0 ? #b7e3ff : #f7c4a9;
    }
    for mode`);
assert.match(source,/landscape\.png/);
assert.doesNotMatch(source,/svg-meet: true/);
const result=compile('import { RFluentProvider } from "../../base/provider.slint";\n'+source);
assert.match(result,/RImage\s*\{[^}]*rtl:\s*vm-scope-\d+\.rtl;/);
assert.match(result,/RImage\s*\{[^}]*theme-index:\s*vm-scope-\d+\.theme-index;/);
fs.writeFileSync(path.join(dir,'bitmap.slint'),result);

const build=path.resolve(__dirname,'../.local/image-window');
fs.mkdirSync(build,{recursive:true});
const generated=result.replace('in property <bool> dark;', 'in property <image> bitmap; in property <bool> dark;')
 .replace('@image-url("landscape.png")','root.bitmap').replace('component ImageGallery','component BitmapGallery');
assert.match(generated,/source: root.bitmap/);
const file=path.join(build,'bitmap.slint');
if(!fs.existsSync(file)||fs.readFileSync(file,'utf8')!==generated)fs.writeFileSync(file,generated);
