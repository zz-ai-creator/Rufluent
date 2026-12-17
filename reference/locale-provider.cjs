const path=require('node:path'),assert=require('node:assert/strict');
const slint=require('slint-ui'),compile=require('../tools/provider.cjs');
const source=compile(`
import { RFluentProvider } from "../base/provider.slint";
import { RBody1, RText, FluentFonts } from "../base/typography.slint";
import { RFluentButton } from "../base/fluent-buttons.slint";
import { RTextArea } from "../base/inputs.slint";
import { RSwitch } from "../base/switch.slint";
import { RCheckBox } from "../base/checkbox.slint";
import { RInput, RLabel } from "../base/field.slint";
import { RRadio } from "../base/radio.slint";
import { RSearchBox } from "../base/search.slint";
import { RSelect } from "../base/select.slint";
import { ROption } from "../base/listbox.slint";
import { ROptionGroup } from "../base/listbox.slint";
import { REditableCombobox } from "../base/combobox.slint";
import { RSpinButton } from "../base/spin.slint";
import { RTab } from "../base/tabs.slint";
import { RLink } from "../base/link.slint";
import { RBadge } from "../base/badge.slint";
import { RDivider } from "../base/divider.slint";
import { RSpinner } from "../base/spinner.slint";
import { RBreadcrumbButton } from "../base/breadcrumb.slint";
import { RMessageBarTitle, RMessageBarBody } from "../base/message-bar.slint";
import { RDialogTitle, RDialogContent } from "../base/dialog-v9.slint";
import { RTreeItemLayout } from "../base/tree.slint";
import { RListItem } from "../base/list.slint";
import { RTableCellLayout, RTableHeaderCell } from "../base/table.slint";
import { RAccordion, RAccordionHeader } from "../base/accordion.slint";
import { RAvatar } from "../base/avatar.slint";
component Section inherits Rectangle {
    a := RText { text: "项目 Alpha"; }
    b := RSwitch { text: "自动保存"; }
    c := RInput { placeholder: "项目名称"; }
    d := RCheckBox { text: "项目"; }
    e := RLabel { text: "项目"; }
    f := RFluentButton { label: "确定"; }
    g := RTextArea { value: "项目 Alpha"; }
    item0 := RRadio { label:"项目"; }
    item1 := RSearchBox { placeholder:"搜索"; }
    item2 := RSelect { options:[{label:"项目",value:"1"}]; }
    item3 := ROption { text:"项目"; }
    item4 := ROptionGroup { label:"项目"; }
    item5 := REditableCombobox { placeholder:"搜索"; }
    item6 := RSpinButton { controlled:true; display-value:"12 个"; }
    testRTab := RTab { item:{label:"项目"}; }
    testRLink := RLink { text:"项目"; }
    testRBadge := RBadge { text:"项目"; }
    testRDivider := RDivider { text:"项目"; }
    testRSpinner := RSpinner { label:"项目"; }
    testRBreadcrumbButton := RBreadcrumbButton { item:{label:"项目"}; }
    testRMessageBarTitle := RMessageBarTitle { text:"项目"; }
    testRMessageBarBody := RMessageBarBody { message:"项目"; }
    testRDialogTitle := RDialogTitle { heading:"项目"; }
    testRDialogContent := RDialogContent { message:"项目"; }
    branch := RTreeItemLayout { node:{label:"项目",description:"说明",aside:"共享"}; }
    row := RListItem { record:{text:"文件"}; }
    cell := RTableCellLayout { value:{text:"名称",description:"说明"}; }
    column := RTableHeaderCell { label:"负责人"; }
    group := RAccordion { items:[{value:"a",label:"项目 Alpha",body:"已同步 3 个文件。"},{value:"b",label:"项目 Beta",body:"项目",body-runs:[]},{value:"c",label:"ملف Alpha",body:"Alpha 3",body-ltr:false},{value:"d",label:"项目 Alpha\\n同步 Beta",body:"上传 2 个文件\\n\\n等待 Sync 完成",hard-breaks:true}]; }
    heading := RAccordionHeader { entry:{label:"项目 Alpha"}; }
    avatar := RAvatar { initials:"林"; }
    out property<bool> runs-ok: group.items[0].label-source == group.items[0].label && group.items[0].body-source == group.items[0].body &&
        group.items[3].body-source == group.items[3].body && group.items[3].label-paragraphs.length == 2 && group.items[3].body-paragraphs.length == 3 &&
        group.items[3].body-paragraphs[1].text == "" && group.items[3].body-paragraphs[2].runs.length > 1 &&
        group.items[0].label-ltr && !group.items[0].body-ltr &&
        !group.items[2].label-ltr && !group.items[2].body-ltr &&
        group.items[0].label-flow.length > 2 && group.items[0].body-flow.length > 3 &&
        group.items[0].label-runs.length > 1 && group.items[0].body-runs.length > 2 &&
        group.items[1].label-runs.length > 1 && group.items[1].body-runs.length == 0 && heading.entry.label-runs.length > 1;
    out property<string> faces:
        heading.font-family+"|"+branch.font-family+"|"+branch.description-font-family+"|"+branch.aside-font-family+"|"+
        row.font-family+"|"+cell.font-family+"|"+cell.description-font-family+"|"+
        column.font-family+"|"+avatar.font-family+"|"+
        a.font-family+"|"+
        b.font-family+"|"+
        c.font-family+"|"+
        d.font-family+"|"+
        e.font-family+"|"+
        f.font-family+"|"+
        g.font-family+"|"+
        item0.font-family+"|"+
        item1.font-family+"|"+
        item2.font-family+"|"+
        item3.font-family+"|"+
        item4.font-family+"|"+
        item5.font-family+"|"+
        testRTab.font-family+"|"+
        testRLink.font-family+"|"+
        testRBadge.font-family+"|"+
        testRDivider.font-family+"|"+
        testRSpinner.label-font-family+"|"+
        testRBreadcrumbButton.font-family+"|"+
        testRMessageBarTitle.font-family+"|"+
        testRMessageBarBody.font-family+"|"+
        testRDialogTitle.font-family+"|"+
        testRDialogContent.font-family+"|"+
        item6.font-family;
}
export component Demo inherits Window {
    in-out property<string> system <=> FluentFonts.system-lang;
    in-out property<string> app <=> FluentFonts.app-lang;
    in property<string> area;
    in property<string> family;
    global-text := RText { text:"项目 Alpha"; }
    numeric := RSpinButton { placeholder:"数量"; }
    out property<string> number-face:numeric.font-family;
    latin := RText { text:"Hello"; }
    RFluentProvider {
        section := Section {}
        RFluentProvider { lang:root.area; font-context:root.family;
            nested := Section {}
            RFluentProvider {
                inherited := RBody1 { text:"项目"; }
                explicit := RSwitch { lang:"ja"; text:"東京"; font-family:"Meiryo"; }
                named := RListItem { record:{text:"项目",font-family:"Meiryo"}; }
                mixed := RTableCellLayout { value:{text:"README",description:"说明"}; }
                fixed := RSpinner { label:"项目"; label-font-family:"Meiryo"; }
                korea := RText { lang:"ko"; text:"한국어"; }
            }
        }
    }
    out property<bool> generated: section.runs-ok && nested.runs-ok;
    out property<string> system-face:global-text.font-family;
    out property<string> english:latin.font-family;
    out property<string> app-faces:section.faces;
    out property<string> local-faces:nested.faces;
    out property<string> custom-row:named.font-family;
    out property<string> mixed-faces:mixed.font-family+"|"+mixed.description-font-family;
    out property<string> pinned:fixed.label-font-family;
    out property<string> inner:inherited.font-family+"|"+explicit.font-family+"|"+korea.font-family;
}`);
const {Demo}=slint.loadSource(source,path.join(__dirname,'locale-provider.slint'),{quiet:true,style:'fluent'});
const ui=new Demo();
assert.equal(ui.generated,true);
const families=new Map([['zh-CN','Microsoft YaHei'],['zh_Hant_TW','Microsoft JhengHei'],['zh-HK','Microsoft JhengHei'],['ja-JP','Yu Gothic'],['ko-KR','Malgun Gothic'],['en-US','Segoe UI']]);
const all=face=>Array(33).fill(face).join('|');
let count=0;
for(const [locale,face] of families){
 ui.system=locale;ui.app='';ui.area='ja-JP';ui.family='';
 assert.equal(ui.system_face,face);assert.equal(ui.english,'Segoe UI');assert.equal(ui.number_face,'Segoe UI');
 assert.equal(ui.app_faces,all(face));
 assert.equal(ui.local_faces,all('Yu Gothic'));
 assert.equal(ui.inner,'Yu Gothic|Meiryo|Malgun Gothic');
 assert.equal(ui.mixed_faces,'Segoe UI|Yu Gothic');
 ui.family='Verdana';
 assert.equal(ui.mixed_faces,'Verdana|Verdana');
 assert.equal(ui.custom_row,'Meiryo');
 assert.equal(ui.pinned,'Meiryo');
 assert.equal(ui.local_faces,all('Verdana'));
 assert.equal(ui.inner,'Verdana|Meiryo|Verdana');
 ui.app='zh-Hant';assert.equal(ui.app_faces,all('Microsoft JhengHei'));
 assert.equal(ui.local_faces,all('Verdana'));
 ui.app='';assert.equal(ui.app_faces,all(face));
 count++;
}
console.log(count,'system locales with runtime app, nested scope, font and control overrides passed');
