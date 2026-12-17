const vmUtf8=require('../tools/utf8.cjs');
const assert=require('node:assert/strict'),path=require('node:path'),slint=require('slint-ui');
const compile=require('../tools/provider.cjs');
const themes=Object.values(vmUtf8.json(require('node:path').resolve(__dirname,'../catalog/themes.json')).themes);
const src=compile('import { RFluentProvider as Scope } from "../base/provider.slint";\n'+
 'import { RBody1 } from "../base/typography.slint";\n'+
 'component Card inherits Rectangle { caption := RBody1 { text:"{theme-index: 9;}"; } out property <int> seen: caption.theme-index; out property <bool> dir: caption.rtl; }\n'+
 'export component Probe inherits Window { in property <int> scheme; in property <bool> reverse;\n'+
 '  outer := Scope { theme-index: root.scheme; rtl: root.reverse;\n'+
 '    Rectangle { /* } */ first := Card {} }\n'+
 '    Scope { theme-index: 6; second := Card {} third := Card { theme-index: 2; rtl:false; } }\n'+
 '    last := Card {} }\n'+
 '  out property <int> a:first.seen; out property <int> b:second.seen; out property <int> c:third.seen; out property <int> d:last.seen;\n'+
 '  out property <bool> l:first.dir; out property <bool> m:second.dir; out property <bool> n:third.dir;\n'+
 '  out property <length> fs: outer.font-size; out property <length> lh:outer.line-height; out property <int> wt:outer.font-weight; }');
const obj=slint.loadSource(src,path.resolve(__dirname,'probe.slint'),{style:'fluent',quiet:true});
const w=new obj.Probe();
for(const index of [0,1,2,3,4,5,6,0,-1]){
 for(const reverse of [false,true]){
  w.scheme=index;w.reverse=reverse;
  assert.deepEqual([w.a,w.b,w.c,w.d,w.l,w.m,w.n],[index,6,2,index,reverse,reverse,false]);
  const t=themes[Math.max(0,index)];
  assert.deepEqual([w.fs,w.lh,w.wt],[parseFloat(t.fontSizeBase300),parseFloat(t.lineHeightBase300),Number(t.fontWeightRegular)]);
 }
}
console.log('18 live theme/direction transitions passed');


// Verify the entire generated typography family through the same scope compiler.
{
 const styles=Object.keys(vmUtf8.json(path.resolve(__dirname,'../catalog/themes.json')).typography)
    .map(k=>'R'+k[0].toUpperCase()+k.slice(1));
 assert.equal(styles.length,17);
 const names=['RText',...styles];
 const source=compile(`
 import { RFluentProvider } from "../base/provider.slint";
 import { FluentFonts, ${names.join(',')} } from "../base/typography.slint";
 export component TextProbe inherits Window {
    in property <string> locale;
    in property <int> scheme;
    in-out property <string> family <=> FluentFonts.base;
    RFluentProvider {
        lang: root.locale; theme-index: root.scheme;
        ${names.map((name,i)=>'line'+i+' := '+name+' { text: "文字"; }').join('\n')}
        RFluentProvider { lang: "ja-JP"; nested := RBody1 {} }
        latin := RBody1 { lang: "en"; }
        explicit := RBody1 { font-family: "Georgia"; }
        mono := RText { font: monospace; }
        number := RText { font: numeric; }
    }
    out property <string> fonts: ${names.map((_,i)=>'line'+i+'.font-family').join(' + "|" + ')};
    out property <string> other: nested.font-family + "|" + latin.font-family + "|" +
        explicit.font-family + "|" + mono.font-family + "|" + number.font-family;
 }`);
 const probe=new (slint.loadSource(source,path.join(__dirname,'provider-text.slint'),{style:'fluent',quiet:true}).TextProbe)();
 for(const [locale,font] of [['zh-CN','Microsoft YaHei'],['zh_HANS','Microsoft YaHei'],
     ['ja','Yu Gothic'],['jaX','Segoe UI'],['en','Segoe UI'],['ko-KR','Malgun Gothic'],['','Segoe UI']]){
    probe.locale=locale;
    assert.deepEqual(probe.fonts.split('|'),names.map(()=>font));
    assert.equal(probe.other,'Yu Gothic|Segoe UI|Georgia|Consolas|Bahnschrift');
 }
 probe.locale='ja-JP';
 probe.family='Verdana';
 assert.deepEqual(probe.fonts.split('|'),names.map(()=>'Verdana'));
 probe.scheme=7;
 assert.deepEqual(probe.fonts.split('|'),names.map(()=>'Arial'));
 console.log('Provider language and font precedence passed for',names.length,'text components');
}
