const vmUtf8=require('../tools/utf8.cjs');
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const fluent=require('@fluentui/react-components'),{generate,schemes}=require('./theme-lib.cjs');
const themes=Object.fromEntries(schemes.map(k=>[k,fluent[k]]));
for(const theme of Object.values(themes)){
 assert.equal(Object.keys(theme).length,459);
 assert.deepEqual(Object.keys(theme).sort(),Object.keys(themes.webLightTheme).sort());
}
const write=(name,value)=>{
 const target=path.resolve(__dirname,'..',name);
 if(process.argv.includes('--check'))assert.equal(vmUtf8.read(target).replaceAll('\r\n','\n')===value,true,name+' is not current');
 else fs.writeFileSync(target,value);
};
write('catalog/themes.json',JSON.stringify({themes,typography:fluent.typographyStyles},null,2)+'\n');
write('tokens/fluent.slint',generate(themes));
const scopedThemes=require('./variants.cjs').resolve(themes,vmUtf8.json(require('node:path').resolve(__dirname,'../tokens/variants.json')));
write('tokens/scoped.slint',generate(scopedThemes,true));
console.log(schemes.length,'schemes',Object.keys(fluent.webLightTheme).length,'tokens',Object.keys(fluent.typographyStyles).length,'text styles');
const {slug}=require('./theme-lib.cjs');
const header='// Generated from the locked React theme. See licenses/tokens.txt.\nimport { Fluent as F } from "../tokens/fluent.slint";\n';
const upper=s=>s[0].toUpperCase()+s.slice(1);
const scale=(prefix)=>Array.from({length:10},(_,i)=>{
 const size=(i+1)*100;
 const key=prefix+(size<700?'Base':'Hero')+size;
 assert.ok(key in themes.webLightTheme);
 return size===300?'':'size == '+size+' ? F.'+slug(key)+' : ';
}).join('')+'F.'+slug(prefix+'Base300');
// Slint 1.19 has no character-class predicate. Generate short chains so that
// the interpreter can skip this scan for non-CJK locales and custom fonts.
const printable=Array.from({length:95},(_,i)=>String.fromCharCode(32+i)).filter(c=>!/[A-Z]/.test(c));
const asciiSteps=[];
for(let i=0;i<printable.length;i+=8){
 const strip=printable.slice(i,i+8).map(c=>'.replace-all('+JSON.stringify(c)+',"")').join('');
 asciiSteps.push('        let rest'+i+' = '+(i?'rest'+(i-8):'sample.to-lowercase()')+strip+';');
}
let text=header+`export enum FluentFont { base, monospace, numeric }
export enum FluentWeight { regular, medium, semibold, bold }
export enum FluentAlign { start, center, end }
export global FluentFonts {
    // System values are supplied once per window by the platform adapter.
    pure callback script-language(string) -> string;
    in-out property <string> system-lang;
    in-out property <string> app-lang;
    out property <string> language: app-lang != "" ? app-lang : system-lang;
    in-out property <string> simplified: "Microsoft YaHei";
    in-out property <string> traditional: "Microsoft JhengHei";
    in-out property <string> japanese: "Yu Gothic";
    in-out property <string> korean: "Malgun Gothic";
    in-out property <string> base: "Segoe UI";
    in-out property <string> monospace: "Consolas";
    in-out property <string> numeric: "Bahnschrift";
    pure public function matches-language(locale:string, tag:string) -> bool {
        let normalized = (locale == "" ? language : locale).to-lowercase().replace-all("_","-");
        return normalized == tag || normalized.starts-with(tag + "-");
    }
    pure public function printable-ascii(sample:string) -> bool {
${asciiSteps.join('\n')}
        return rest${(asciiSteps.length-1)*8} == "";
    }
    pure public function text-face(locale:string, sample:string) -> string {
        let face = localized-base(locale);
        if (face == base && base == "Segoe UI" && sample != "") {
            let hint = script-language(sample);
            if hint != "" { return localized-base(hint); }
        }
        if (face != base && sample != "" && printable-ascii(sample)) { return base; }
        return face;
    }
    pure public function run-face(locale:string, kind:int) -> string {
        if (kind == 0) { return base; }
        if (kind == 1) { return korean; }
        if (kind == 6) { return japanese; }
        if (matches-language(locale,"ja")) { return kind == 3 || kind == 5 ? "SimSun" : japanese; }
        if (matches-language(locale,"ko")) { return kind >= 4 ? "SimSun" : korean; }
        let face = localized-base(locale);
        return face == base ? "Noto Sans SC" : face;
    }
    pure public function localized-base(locale:string) -> string {
        if (base != "Segoe UI") { return base; }
        if (matches-language(locale,"ja")) { return japanese; }
        if (matches-language(locale,"ko")) { return korean; }
        if (matches-language(locale,"zh-hant") || matches-language(locale,"zh-tw") ||
            matches-language(locale,"zh-hk") || matches-language(locale,"zh-mo")) { return traditional; }
        if (matches-language(locale,"zh")) { return simplified; }
        return base;
    }
}
// Internal drawing primitive for composite controls with their own reading order.
export component RTextVisual {
    in property <string> lang: FluentFonts.language;
    in property <string> font-context;
    in property <string> text;
    in property <bool> font-italic: italic;
    in property <length> baseline-offset: font-family == "Consolas" ?
        round((font-size/1px - 3)/12)*1px : font-family == "Segoe UI" &&
        (font-size == 14px || font-size == 16px || font-size == 28px || font-size == 40px) ? -1px : 0px;
    in property <[{kind:int,value:string}]> font-runs;
    private property <bool> segmented: font-runs.length > 0 && font == FluentFont.base &&
        FluentFonts.base == "Segoe UI" && S.face-base(root.theme-index,"") == "" &&
        font-family == FluentFonts.text-face(lang,text) && !rtl;
    in property <[{kind:int,value:string}]> font-flow;
    preferred-width: segmented ? intrinsic.preferred-width : glyphs.preferred-width;
    private property <bool> flowing: segmented && font-flow.length > 1 &&
        wrap == TextWrap.word-wrap && ((has-boxes && flow-boxes[flow-boxes.length - 1].top > 0px) ||
            self.width < intrinsic.preferred-width);
    private property <bool> show-runs: segmented && (flowing || self.width >= intrinsic.preferred-width);
    intrinsic := HorizontalLayout {
        x: root.ink-x; y: 0px; width: root.width; height: root.height; alignment: start;
        for part in root.font-runs: Rectangle {
            width: (single-metric.preferred-width - single-delimiter.preferred-width)/8;
            horizontal-stretch: 0;
            height: root.height;
            single-metric := Text {
                accessible-role: none; visible: false; width: 0px; height: 0px;
                private property <string> unit: part.value + "|";
                text: unit + unit + unit + unit + unit + unit + unit + unit;
                font-family: single-painted.font-family; font-size: root.font-size;
                font-italic: root.font-italic; font-weight: single-painted.font-weight;
            }
            single-delimiter := Text {
                accessible-role: none; visible: false; width: 0px; height: 0px; text: "||||||||";
                font-family: single-painted.font-family; font-size: root.font-size;
                font-italic: root.font-italic; font-weight: single-painted.font-weight;
            }
            single-painted := Text {
                visible: root.show-runs && !root.flowing; accessible-role: none; text: part.value; color: root.color;
                x: 0px; y: self.font-family == "SimSun" ? (root.font-size == 12px ? 1px : 0px) :
                    self.font-family == "Microsoft YaHei" ? (root.font-size == 12px ? 0px : -1px) :
                    self.font-family == "Yu Gothic" ? (root.font-size == 12px ? 1px : 0px) :
                    self.font-family == "Segoe UI" &&
                    (root.font-size == 14px || root.font-size == 16px || root.font-size == 28px || root.font-size == 40px) ? -1px : root.baseline-offset;
                width: parent.width + 1phx; height: parent.height;
                font-family: FluentFonts.run-face(root.lang,part.kind);
                font-size: root.font-size; font-italic: root.font-italic;
                font-weight: self.font-family == "Segoe UI" && root.font-weight == 500 ? 600 : root.font-weight;
                horizontal-alignment: left; vertical-alignment: root.vertical-alignment;
                line-height-factor: root.line-height / (self.font-metrics.ascent - self.font-metrics.descent);
            }
        }
    }
    space-metric := Text {
        visible: false; accessible-role: none; width: 0px; height: 0px;
        text: "        |"; font-family: FluentFonts.base; font-size: root.font-size;
        font-weight: root.font-weight; font-italic: root.font-italic;
    }
    mark := Text {
        visible: false; accessible-role: none; width: 0px; height: 0px;
        text: "|"; font-family: FluentFonts.base; font-size: root.font-size;
        font-weight: root.font-weight; font-italic: root.font-italic;
    }
    private property <length> space: (space-metric.preferred-width - mark.preferred-width)/8;
    // Optional positions provided by the compiler or host. Spaces only advance within a row.
    in property <[{left:length,top:length,extent:length}]> flow-boxes;
    private property <bool> has-boxes: flow-boxes.length > 0 && flow-boxes.length == font-flow.length;
    private property <bool> placed: flowing && has-boxes;
    private property <length> flow-height: placed ?
        flow-boxes[flow-boxes.length - 1].top + line-height : runs.preferred-height;
    pure public function punctuation-advance(word:string, edge:length, gap:bool) -> length {
        let full = word.character-count * font-size;
        let face = FluentFonts.run-face(lang,2);
        if (face == "Malgun Gothic") {
            // Malgun Gothic corner brackets advance 1169 of 2048 units.
            let count = word.character-count - word.replace-all("「","").replace-all("」","").character-count;
            return full - count*font-size*879/2048;
        }
        let end-x = edge + (gap ? space : 0px) + full;
        if ((face == "Yu Gothic" || face == "Noto Sans SC") && word.ends-with("）") &&
            end-x > self.width && end-x - font-size/2 <= self.width) { return full - font-size/2; }
        return full;
    }
    pure public function next-word(edge:length, row:length, word:length, gap:bool)
        -> {left:length,top:length,end-x:length} {
        let start = edge + (gap ? space : 0px);
        let newline = edge > 0px && start + word > self.width;
        let left = newline ? 0px : start;
        return {left:left,top:row + (newline ? line-height : 0px),end-x:left + word};
    }
    runs := FlexboxLayout {
        x: root.ink-x; y: root.vertical-alignment == TextVerticalAlignment.top ? 0px :
            (root.height - root.flow-height) * (root.vertical-alignment == TextVerticalAlignment.bottom ? 1 : 0.5);
        width: root.width*64; height: self.preferred-height;
        alignment: root.align == FluentAlign.center ? center : root.align == FluentAlign.end ? end : start;
        cross-axis-line-alignment: start;
        for part[index] in root.flowing ? root.font-flow : []: Rectangle {
            private property <length> advance: (metric.preferred-width - delimiter.preferred-width)/8;
            private property <length> draw-x: !root.placed ? (after-leading-space ? 0px : self.x/64) :
                root.flow-boxes[index].left + max(0px,root.width - root.flow-boxes[index].extent) *
                (root.horizontal-alignment == TextHorizontalAlignment.center ? 0.5 :
                root.horizontal-alignment == TextHorizontalAlignment.right ? 1 : 0);
            // An isolated separator can wrap to the beginning of the next row.
            private property <bool> after-leading-space: index > 0 &&
                root.font-flow[index - 1].value == " " && abs(self.x/64 - root.space) < 0.02px;
            width: (part.value == " " ? root.space : advance)*64;
            height: root.line-height;
            metric := Text {
                accessible-role: none; visible: false; width: 0px; height: 0px;
                private property <string> unit: part.value.replace-all(" ","") + "|";
                text: unit + unit + unit + unit + unit + unit + unit + unit;
                font-family: painted.font-family; font-size: root.font-size;
                font-italic: root.font-italic; font-weight: painted.font-weight;
            }
            delimiter := Text {
                accessible-role: none; visible: false; width: 0px; height: 0px; text: "||||||||";
                font-family: painted.font-family; font-size: root.font-size;
                font-italic: root.font-italic; font-weight: painted.font-weight;
            }
            painted := Text {
                visible: root.show-runs; accessible-role: none; text: part.value; color: root.color;
                x: parent.draw-x - parent.x;
                y: (root.placed ? root.flow-boxes[index].top - parent.y : 0px) +
                    (self.font-family == "SimSun" ? (root.font-size == 12px ? 1px : 0px) :
                    self.font-family == "Microsoft YaHei" ? (root.font-size == 12px ? 0px : -1px) :
                    self.font-family == "Yu Gothic" ? (root.font-size == 12px ? 1px : 0px) :
                    self.font-family == "Segoe UI" &&
                    (root.font-size == 14px || root.font-size == 16px || root.font-size == 28px || root.font-size == 40px) ? -1px : root.baseline-offset);
                width: parent.width/64 + 1phx; height: parent.height;
                font-family: FluentFonts.run-face(root.lang,part.kind);
                font-size: root.font-size; font-italic: root.font-italic;
                font-weight: self.font-family == "Segoe UI" && root.font-weight == 500 ? 600 : root.font-weight;
                horizontal-alignment: left; vertical-alignment: root.vertical-alignment;
                line-height-factor: root.line-height / (self.font-metrics.ascent - self.font-metrics.descent);
            }
        }
    }
    preferred-height: flowing ? flow-height : show-runs ? line-height : max(line-height,round(glyphs.preferred-height / line-height)*line-height);
    in property <FluentFont> font;
    in property <FluentWeight> weight;
    in property <FluentAlign> align;
    in property <int> size: 300;
    in property <bool> rtl;
    in property <bool> italic;
    in property <bool> underline;
    in property <bool> strikethrough;
    in property <bool> truncate;
    in property <bool> multiline: true;
    in property <length> line-height: ${scale('lineHeight')};
    in property <length> font-size: ${scale('fontSize')};
    in property <int> font-weight: weight == FluentWeight.bold ? F.font-weight-bold : weight == FluentWeight.semibold ? F.font-weight-semibold :
        weight == FluentWeight.medium ? F.font-weight-medium : F.font-weight-regular;
    in property <string> font-family: font == FluentFont.numeric ? S.face-numeric(root.theme-index,FluentFonts.numeric) : font == FluentFont.monospace ? S.face-monospace(root.theme-index,FluentFonts.monospace) : font-context != "" ? font-context : S.face-base(root.theme-index,FluentFonts.text-face(root.lang,root.text));

    in property <color> color: F.color-neutral-foreground1;
    in property <TextHorizontalAlignment> horizontal-alignment: align == FluentAlign.center ? center : (align == FluentAlign.end) != rtl ? right : left;
    in property <TextVerticalAlignment> vertical-alignment: center;
    in property <TextWrap> wrap: multiline ? word-wrap : no-wrap;
    in property <TextOverflow> overflow: truncate && !multiline ? elide : clip;
    stride := Text {
        visible: false; accessible-role: none; width: 0px; height: 0px;
        text: "M\\nM\\nM\\nM\\nM\\nM\\nM\\nM\\nM\\nM\\nM\\nM\\nM\\nM\\nM\\nM";
        font-family: root.font-family; font-size: root.font-size; font-weight: root.font-weight;
        line-height-factor: root.line-height/max(1phx,self.font-metrics.ascent - self.font-metrics.descent);
    }
    in property <float> line-height-factor: stride.line-height-factor * (root.font-family == "Yu Gothic" ?
        16*root.line-height/max(1phx,stride.preferred-height) : 1);
    // CSS normal wrapping allows a single unbreakable Latin word to overflow.
    private property <bool> latin-word: wrap == TextWrap.word-wrap && !show-runs &&
        self.width < glyphs.preferred-width && text.replace-all(" ","") == text &&
        text.replace-all("-","") == text && FluentFonts.printable-ascii(text);
    glyphs := Text {
        visible: !root.show-runs;
        accessible-role: none; text: root.text; color: root.color;
        x: 0px; y: root.baseline-offset; width: root.latin-word ? self.preferred-width : root.width; height: root.height;
        font-family: root.font-family; font-size: root.font-size; font-italic: root.font-italic;
        // Windows Chromium resolves medium to the semibold face for both families.
        font-weight: (root.font-family == "Segoe UI" || root.font-family == "Bahnschrift") && root.font-weight == 500 ? 600 : root.font-weight;
        horizontal-alignment: root.horizontal-alignment; vertical-alignment: root.vertical-alignment;
        line-height-factor: root.line-height-factor; wrap: root.wrap; overflow: root.overflow;
    }
    @children
    private property <length> ink-width: min(self.width,self.preferred-width);
    private property <length> ink-x: self.horizontal-alignment == TextHorizontalAlignment.center ? (self.width - ink-width)/2 :
        self.horizontal-alignment == TextHorizontalAlignment.right ? self.width - ink-width : 0px;
    if underline || strikethrough: Rectangle {
        x: root.ink-x; y: root.baseline-offset; width: root.ink-width; height: root.height;
        if root.underline: Rectangle {
            y: round((parent.height + glyphs.font-metrics.ascent + glyphs.font-metrics.descent)/2/1px)*1px + 1px;
            height: max(1px,root.font-size/16); background: root.color;
        }
        if root.strikethrough: Rectangle {
            y: parent.height/2 - (root.font-family == "Consolas" ? round(root.font-size/7px)*1px : 0px); height: max(1px,root.font-size/16); background: root.color;
        }
    }
}
export component RText inherits RTextVisual {
    accessible-role: AccessibleRole.text; accessible-label: self.text;
}

`;
for(const [name,style] of Object.entries(fluent.typographyStyles)){
 const prop=k=>'F.'+slug(style[k].slice(6,-1));
 const size=Number(style.fontSize.match(/(\d+)\)$/)[1]);
 const weight=prop('fontWeight').split('-').pop();
 text+='export component R'+upper(name)+' inherits RText {\n    '+(size===300?'':'size: '+size+'; ')+(weight==='regular'?'':'weight: FluentWeight.'+weight+';')+'\n    min-height: self.line-height;\n}\n';
}
write('base/typography.slint',text.replace('Fluent as F','Scoped as S').replace('tokens/fluent','tokens/scoped')
 .replace('export component RTextVisual {','export component RTextVisual {\n    in property <int> theme-index: -1;')
 .replace(/F\.([a-z0-9-]+)/g,'S.$1(root.theme-index)'));
let shadow=header.replace('Fluent as F','Scoped as S').replace('tokens/fluent','tokens/scoped')+'export component RShadow inherits Rectangle {\n    in property <float> reveal: 1;\n    in property <int> theme-index: -1;\n    in property <int> level: 2;\n    in property <bool> brand;\n    in property <length> radius: S.border-radius-medium(root.theme-index);\n    in property <color> fill: S.color-neutral-background1(root.theme-index);\n';
for(const layer of [1,0]){
 shadow+='    Rectangle {\n        background: root.fill; border-radius: root.radius;\n';
 for(const [attr,suffix] of [['offset-y','y'],['blur','blur'],['color','color']]){
  const term=n=>'(root.brand ? F.shadow'+n+'-brand-'+suffix+layer+' : F.shadow'+n+'-'+suffix+layer+')';
  const expr=[64,28,16,8,4].map(n=>'root.level >= '+n+' ? '+term(n)+' : ').join('')+term(2);
  const field='layer-'+suffix+layer;
  shadow+='        private property <'+(attr==='color'?'color':'length')+'> '+field+': '+expr+';\n';
  const scaled=attr==='color'?field+'.with-alpha('+field+'.alpha/255*root.reveal)':field+'*root.reveal';
  shadow+='        drop-shadow-'+attr+': '+scaled+';\n';
 }
 shadow+='    }\n';
}
write('base/shadow.slint',shadow.replace(/F\.(shadow[0-9a-z-]+-(?:color|blur|y)[01])/g,'S.$1(root.theme-index)')+'    @children\n}\n');
write('gallery/only-theme.slint',require('./native-theme.cjs')(themes.webLightTheme,fluent.typographyStyles)+'\n');
write('gallery/color-matrix.slint',require('./color-matrix.cjs')(themes));
