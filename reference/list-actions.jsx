import React from "react";
import {createRoot} from "react-dom/client";
import {FluentProvider,webLightTheme,webDarkTheme,teamsLightTheme,teamsDarkTheme,teamsLightV21Theme,teamsDarkV21Theme,teamsHighContrastTheme,List,ListItem,Button} from "@fluentui/react-components";
import {Edit20Regular,Copy20Regular,Delete20Regular} from "@fluentui/react-icons";
const icons=[Edit20Regular,Copy20Regular,Delete20Regular];
const root=createRoot(document.querySelector("#root"));
import variants from '../tokens/variants.json';


const studio={...webLightTheme,...variants.studio.tokens};
const themes=[webLightTheme,webDarkTheme,teamsLightTheme,teamsDarkTheme,teamsLightV21Theme,teamsDarkV21Theme,teamsHighContrastTheme,studio,{...studio,...variants.studioOcean.tokens}];
window.show=({scheme,dark,rtl,mode,composite,labels,order,buttons,disabled})=>{
 window.events=[];
 root.render(<FluentProvider theme={scheme>=0?themes[scheme]:dark?webDarkTheme:webLightTheme} dir={rtl?"rtl":"ltr"} style={{height:labels?520:220}}>
 <List aria-label="Files" navigationMode={composite?"composite":"items"} selectionMode={mode==="none"?undefined:mode}
 defaultSelectedItems={mode==="none"?[]:["2"]} onSelectionChange={(_,d)=>events.push("s"+Array.from(d.selectedItems).sort().join(""))}
 style={{position:"absolute",left:24,top:16,width:252}}>
 {(order||[0,1,2,3,4]).map(i=><ListItem data-id={i} key={i} value={String(i)}
 disabledSelection={i===1} onAction={e=>{events.push("a"+i);if(i===3)e.preventDefault()}}><span style={{flex:1}}>{(labels||["Design","Assets","Export","Review","Publish"])[i]}</span>
 {(buttons??[0,1,2]).map(j=>{const Icon=icons[j];return <Button key={j} size="small" appearance="subtle" icon={<Icon/>}
 aria-label={["Edit","Copy","Delete"][j]} disabled={(i===1&&j===1)||disabled===j} onClick={e=>{e.stopPropagation();events.push("b"+i+j)}}/>})}</ListItem>)}
 </List>
 <Button style={{position:"absolute",left:96,top:labels?466:168,width:108}}>Next</Button>
 </FluentProvider>);
};
