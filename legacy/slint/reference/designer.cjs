const vmUtf8=require('../tools/utf8.cjs');
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
process.env.SLINT_BACKEND='winit-skia-software';
const slint=require('slint-ui'),{generate}=require('./theme-lib.cjs');
const {themes}=vmUtf8.json(require('node:path').resolve(__dirname,'../catalog/themes.json'));
const out=path.resolve(__dirname,'../.local');
fs.mkdirSync(out,{recursive:true});
const exporter=require('./designer-export.cjs');
const bridge=path.join(out,'theme-bridge.cjs');
require('esbuild').buildSync({stdin:{resolveDir:__dirname,contents:exporter.source+`
export {createLightTheme,createDarkTheme} from '@fluentui/react-components';
export {getBrandTokensFromPalette} from './vendor/utils/getBrandTokensFromPalette';
export {getOverridableTokenBrandColors,createDarkThemeWithUpdatedMapping} from './vendor/utils/getOverridableTokenBrandColors';
export {getAccessibilityChecker} from './vendor/utils/getAccessibilityChecker';
`},bundle:true,platform:'node',outfile:bridge,define:{'process.env.NODE_ENV':'"production"'}});
const lib=require(bridge);
const g=slint.loadFile(path.resolve(__dirname,'../gallery/designer.slint'),{style:'fluent',quiet:true});
const ui=new g.ThemeDesigner();
let cache,shades,base,overrides=[{},{}],pair,choices;
function paint(hex){
 if(/^#[0-9a-f]+$/i.test(hex))return hex;
 if(hex==='transparent')return '#00000000';
 const [red,green,blue,alpha]=hex.slice(5,-1).split(',').map(Number);
 return {red,green,blue,alpha:Math.round(255*alpha)};
}
const keys=Object.keys(themes.webLightTheme).filter(n=>n.startsWith('color'));
function update(){
 const key=ui.key.trim(),hue=ui.hue/100,v=ui.vibrancy/100;
 ui.valid=/^#[0-9a-f]{6}$/i.test(key);
 if(!ui.valid){ui.export_open=false;ui.status='Enter a six-digit hexadecimal color, e.g. #0F6CBD.';return}
 const id=JSON.stringify([key,hue,v]);
 if(cache!==id){
  shades=lib.getBrandTokensFromPalette(key,{darkCp:v,lightCp:v,hueTorsion:hue});
  base=[lib.createLightTheme(shades),lib.createDarkThemeWithUpdatedMapping(shades)];
  choices=base.map(t=>lib.getOverridableTokenBrandColors(t,shades));
  overrides=[{},{}];cache=id;
  ui.ramp=new slint.ArrayModel(Object.entries(shades).map(([name,value])=>({name,value,paint:value,shade:Number(name)})));
 }
 pair=base.map((t,i)=>({...t,...overrides[i]}));
 const i=+ui.dark,theme=pair[i];
 ui.current=new slint.ArrayModel(keys.map(n=>paint(theme[n])));
 ui.apply();
 if(ui.export_open)snapshot();
 ui.editable=new slint.ArrayModel(Object.keys(choices[i]).map(name=>({name,value:theme[name],paint:paint(theme[name]),shade:Number(Object.keys(shades).find(k=>shades[k]===theme[name])||0)})));
 const check=lib.getAccessibilityChecker(theme);
 const failures=[...check.failedContrastTests,...check.failedLuminosityTests].map(({testInfo:t})=>
   t.currToken+' / '+t.compToken+'    '+(t.ratio!==undefined?t.ratio+' : 1 (target '+t.desiredRatio+')':t.percentDiff.toFixed(1)+'% (target '+t.desiredPercentDiff+'%)'));
 ui.failures=new slint.ArrayModel(failures);
 ui.status=failures.length?failures.length+' accessibility checks need review':'All checked color pairs passed';
}
ui.update=update;
ui.refresh_export=()=>{if(ui.export_open&&ui.valid)snapshot()};
ui.reset=()=>{overrides=[{},{}];update()};
ui.override_token=(name,n)=>{
 if(Object.hasOwn(choices[+ui.dark],name)&&shades[n]){overrides[+ui.dark][name]=shades[n];update()}
};
function snapshot(){
 const data=lib.serialize(exporter.identifier(ui.theme_name),shades,...overrides);
 ui.export_code=data.codeValue;ui.json_light=data.jsonLightValue;ui.json_dark=data.jsonDarkValue;
 ui.sandbox=data.url;
}
ui.show_export=()=>{update();if(ui.valid){snapshot();ui.export_open=true}};
ui.preview=()=>{
 if(!ui.valid||!ui.export_open)return;
 const url=ui.sandbox;
 if(!/^https:\/\/codesandbox\.io\/api\/v1\/sandboxes\/define\?parameters=[A-Za-z0-9_-]+&query=file%3D%2Findex.tsx$/.test(url))throw Error('Invalid sandbox URL');
 const [cmd,args]=process.platform==='win32'?['rundll32.exe',['url.dll,FileProtocolHandler',url]]:process.platform==='darwin'?['open',[url]]:['xdg-open',[url]];
 const child=require('node:child_process').spawn(cmd,args,{windowsHide:true,stdio:'ignore'});
 child.on('error',e=>{ui.status=e.message});
};
ui.save=()=>{
 update();if(!ui.valid)return;
 snapshot();
 const folder=fs.mkdtempSync(path.join(out,'export-'));
 fs.writeFileSync(path.join(folder,'fluent.slint'),generate({...themes,customLight:pair[0],customDark:pair[1]}));
 fs.writeFileSync(path.join(folder,'theme.json'),JSON.stringify({name:ui.theme_name,key:ui.key,hue:ui.hue,vibrancy:ui.vibrancy,shades,light:pair[0],dark:pair[1]},null,2));
 fs.writeFileSync(path.join(folder,'theme.css'),pair.map((t,i)=>(i?'[data-theme=dark]':':root')+' {\n'+Object.entries(t).map(([k,v])=>'  --'+k+': '+v+';').join('\n')+'\n}').join('\n'));
 fs.writeFileSync(path.join(folder,'light.json'),ui.json_light);
 fs.writeFileSync(path.join(folder,'dark.json'),ui.json_dark);
 fs.writeFileSync(path.join(folder,'theme.ts'),"import { createLightTheme, createDarkTheme, type BrandVariants, type Theme } from '@fluentui/react-components';\n"+ui.export_code+"\nexport { lightTheme, darkTheme };\n");
 ui.status=folder;ui.export_open=false;
};
update();
if(process.argv.includes('--test')){
 const actual=()=>Object.values(ui.primary_color.color).slice(0,3).map(x=>x.toString(16).padStart(2,'0')).join('');
 assert.equal(ui.ramp.rowCount(),16);
 for(const dark of [false,true]){
  ui.dark=dark;ui.key='#7651cd';ui.hue=16;ui.vibrancy=25;update();
  assert.equal(ui.current.rowCount(),366);
  assert.equal(actual(),pair[+dark].colorBrandBackground.slice(1).toLowerCase());
  ui.override_token('colorBrandBackground',40);
  assert.equal(actual(),shades[40].slice(1).toLowerCase());
  ui.reset();
  assert.equal(actual(),base[+dark].colorBrandBackground.slice(1).toLowerCase());
 }
 ui.key='bad';ui.update();assert(!ui.valid);
 ui.key='#7651cd';ui.update();
 ui.dark=false;ui.override_token('colorBrandBackground',30);
 ui.dark=true;ui.override_token('colorBrandForeground1',60);
 ui.theme_name='New theme';ui.show_export();
 assert(ui.export_open);
 assert.deepEqual(JSON.parse(ui.json_light),pair[0]);assert.deepEqual(JSON.parse(ui.json_dark),pair[1]);
 assert.match(ui.sandbox,/^https:\/\/codesandbox\.io\/api\/v1\/sandboxes\/define\?parameters=[A-Za-z0-9_-]+&query=file%3D%2Findex.tsx$/);
 assert.match(ui.export_code,/const newTheme:/);
 const compressed=new URL(ui.sandbox).searchParams.get('parameters').replace(/-/g,'+').replace(/_/g,'/');
 const {files}=JSON.parse(require('lz-string').decompressFromBase64(compressed));
 for(const file of ['example.tsx','index.tsx']){
  require('esbuild').transformSync(files[file].content,{loader:'tsx'});
 }
 assert.match(files['index.tsx'].content,/darkTheme.colorBrandForeground1 = newTheme\[60\]/);
 assert.match(files['index.tsx'].content,/darkTheme.colorBrandForeground2 = newTheme\[120\]/);
 assert.equal(exporter.identifier('class'),'brandclass');
 assert.equal(exporter.identifier('123 Red'),'brand123Red');
 assert.equal(exporter.identifier(' '),'myNewTheme');
 ui.save();
 const js=require('esbuild').transformSync(vmUtf8.read(path.join(ui.status,'theme.ts')),{loader:'ts',format:'cjs'}).code;
 const mod={exports:{}};
 new Function('module','require',js)(mod,()=>lib);
 // Upstream objectToString capitalizes hex digits in the TS snippet.
 const normalized=t=>Object.fromEntries(Object.entries(t).map(([k,v])=>[k,/^#[0-9a-f]+$/i.test(v)?v.toLowerCase():v]));
 for(const [i,t] of [mod.exports.lightTheme,mod.exports.darkTheme].entries()){
  assert.equal(Object.keys(t).length,459);assert.deepEqual(normalized(t),normalized(pair[i]));
 }
 const file=path.join(ui.status,'fluent.slint');
 assert(fs.existsSync(file));console.log('Native theme model and exported theme passed:',file);
} else {
 if(process.argv.includes('--custom-dark')){ui.key='#7651cd';ui.dark=true;update()}
 if(process.argv.includes('--export-panel'))ui.show_export();
 ui.run();
}
