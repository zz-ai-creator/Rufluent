import React from "react";
import {createRoot} from "react-dom/client";
import {FluentProvider,webLightTheme,webDarkTheme,TagGroup,InteractionTag,InteractionTagPrimary,InteractionTagSecondary} from "@fluentui/react-components";
const root=createRoot(document.getElementById("root"));
window.events="";
function Group({plain,circular}){
 const [items,setItems]=React.useState(plain?["x","y","z"]:["a","b","c","d"]);
 const labels={a:"Alpha",b:"Beta",c:"Gamma",d:"Delta",x:"Design",y:"Review",z:"Done"};
 return <TagGroup aria-label={plain?"Filters":"Topics"} appearance={plain?"brand":"filled"}
 defaultSelectedValues={plain?["y"]:[]}
 onTagSelect={(_,d)=>{events+=(d.selectedValues.includes(d.value)?"~":"+")+d.value}}
 onDismiss={(_,d)=>{events+="-"+d.value;setItems(items.filter(v=>v!==d.value))}}
 style={{position:"absolute",left:12,top:plain?94:24,width:576}}>
 {items.map(v=><InteractionTag key={v} value={v} disabled={v==="b"} shape={circular?"circular":"rounded"}>
 <InteractionTagPrimary data-part={v+"p"} hasSecondaryAction={!plain}>{labels[v]}</InteractionTagPrimary>
 {!plain&&<InteractionTagSecondary data-part={v+"s"} aria-label={"Remove "+labels[v]}/>}
 </InteractionTag>)}
 </TagGroup>
}
window.show=({dark,rtl,circular})=>root.render(
 <FluentProvider dir={rtl?"rtl":"ltr"} theme={dark?webDarkTheme:webLightTheme} style={{height:160}}>
 <Group circular={circular}/><Group plain circular={circular}/>
 </FluentProvider>);
