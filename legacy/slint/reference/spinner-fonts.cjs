const vmUtf8=require('../tools/utf8.cjs');
const fs=require('fs'),path=require('path'),assert=require('node:assert/strict');
process.env.SLINT_BACKEND='winit-skia-software';
process.env.SLINT_SCALE_FACTOR='1';
const slint=require('slint-ui'),dir=path.resolve(__dirname,'../.local/spinner-themes');
const file=path.resolve(__dirname,'../base/spinner.slint');
const props={face:'caption.font-family',sizepx:'caption.font-size / 1px',weight:'caption.font-weight',linepx:'line / 1px',red:'caption.color.red',green:'caption.color.green',blue:'caption.color.blue',content:'caption.text',leftpx:'caption.x / 1px',widthpx:'caption.width / 1px'};
const type=k=>['face','content'].includes(k)?'string':'float';
const keys=Object.keys(props);
const src=vmUtf8.read(file).replace('caption := Text {',
 keys.map(k=>'out property <'+type(k)+'> measured-'+k+': '+props[k]+';').join('\n')+'\ncaption := Text {')+`
export component FontProbe inherits Window {
    in property <int> scheme;
    in property <int> ordinal;
    in property <int> placement;
    in property <bool> inverted;
    in property <bool> rtl;
    width: 160px; height: 96px;
    item := RSpinner {
        width: 160px; height: 96px;
        theme-index: root.scheme; label: "Loading"; inverted: root.inverted; rtl: root.rtl;
        label-position: [SpinnerPosition.after,SpinnerPosition.after,SpinnerPosition.before,SpinnerPosition.above,SpinnerPosition.below,SpinnerPosition.after][root.placement];
        size: [SpinnerSize.extra-tiny,SpinnerSize.tiny,SpinnerSize.extra-small,SpinnerSize.small,SpinnerSize.medium,SpinnerSize.large,SpinnerSize.extra-large,SpinnerSize.huge][root.ordinal];
    }
    ${keys.map(k=>'out property <'+type(k)+'> '+k+': item.measured-'+k+';').join('\n')}
}`;
const Probe=slint.loadSource(src,file,{style:'fluent',quiet:true}).FontProbe;
const ui=new Probe(),rows=[];
for(const test of vmUtf8.json(path.join(dir,'tests.json'))){
 ui.scheme=test.scheme;ui.rtl=test.rtl;
 vmUtf8.json(path.join(dir,test.id+'.json')).forEach(([,box,,font],i)=>{
    if(!box)return;
    ui.placement=i%6;
    ui.ordinal=Math.floor(i/6);ui.inverted=i%6===5;
    // DirectWrite exposes the 600 face as a separate family in Chrome.
    const family=font[6]==="Segoe UI Semibold" && font[7]==="SegoeUI-Semibold" && font[2]===600?"Segoe UI":font[6];
    const expected=[family,...font.slice(1,6)];
    const actual=[ui.face,ui.sizepx,ui.weight,ui.linepx,`rgb(${ui.red}, ${ui.green}, ${ui.blue})`,ui.content];
    rows.push({theme:test.scheme,rtl:test.rtl,index:i,postscript:font[7],expected,actual,reactLeft:box[0]-i%6*160,nativeLeft:ui.leftpx,reactWidth:box[2],nativeWidth:ui.widthpx});
 });
}
fs.writeFileSync(path.join(dir,'fonts.json'),JSON.stringify(rows,null,2));
assert.equal(rows.length,720);
for(const r of rows)assert.deepEqual(r.actual,r.expected);
const delta=Math.max(...rows.map(r=>Math.abs(r.reactWidth-r.nativeWidth)));
console.log(rows.length,'matched font configurations, max width delta',delta);
const leftDelta=Math.max(...rows.map(r=>Math.abs(r.reactLeft-r.nativeLeft)));
console.log("max horizontal origin delta",leftDelta);
assert(delta<=1 && leftDelta<=1);
