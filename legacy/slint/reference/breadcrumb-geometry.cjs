const path=require('node:path'),assert=require('node:assert/strict');
const {read,json}=require('../tools/utf8.cjs');
process.env.SLINT_BACKEND='winit-skia-software';
process.env.SLINT_SCALE_FACTOR='1';
const slint=require('slint-ui');
const file=path.resolve(__dirname,'../base/breadcrumb.slint');
const src=read(file).replace('    image := Image {',`
    out property <length> glyph-size: image.width;
    out property <length> glyph-top: image.y;
    image := Image {`)+`
export component Geometry inherits Window {
    in property <int> scheme;
    in property <int> column;
    in property <bool> rtl;
    in property <ButtonSize> size;
    button := RBreadcrumbButton {
        size: root.size; theme-index: root.scheme; rtl: root.rtl;
        content-width: root.column == 3 ? 42px : -1px;
        item: {label:"Name",icon:@image-url("../icons/fluent/HomeRegular.svg"),
            icon-only:root.column != 3,href:root.column == 1 ? "#link" : "",
            disabled-focusable:root.column == 2,current:root.column == 4};
        custom := Rectangle { width: 42px; height: 8px; }
    }
    out property <[float]> geom: [button.width/1px,button.height/1px,button.glyph-size/1px,
        button.icon-left/1px,button.glyph-top/1px,button.content-left/1px,custom.y/1px];
    out property <color> ink: button.foreground;
}`;
const {Geometry}=slint.loadSource(src,file,{style:'fluent',quiet:true});
const ui=new Geometry();
let count=0;
for(const test of json(path.resolve(__dirname,'../.local/breadcrumb-icons/tests.json'))){
 for(let i=0;i<3;i++)for(let column=0;column<5;column++){
  const box=test.boxes[i*9+column*2];
  Object.assign(ui,{scheme:test.scheme,rtl:test.rtl,size:['small','medium','large'][i],column});
  const wanted=[box.w,box.h,box.glyph,box.gx,box.gy];
  if(column===3)wanted.push(box.cx,box.cy);
  const actual=Array.from(ui.geom).slice(0,wanted.length);
  assert.deepEqual(actual,wanted,JSON.stringify({test:test.id,i,column,actual,wanted}));
  const {red,green,blue}=ui.ink.color;
  assert.equal('rgb('+[red,green,blue].join(', ')+')',box.color);
  count++;
 }
}
assert.equal(count,270);
console.log(count,'Breadcrumb button dimensions, icon offsets, custom content and foreground matched');
