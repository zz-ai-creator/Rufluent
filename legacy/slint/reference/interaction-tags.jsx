import React from "react";
import {createRoot} from "react-dom/client";
import {FluentProvider,webLightTheme,webDarkTheme,teamsLightTheme,teamsDarkTheme,teamsLightV21Theme,teamsDarkV21Theme,teamsHighContrastTheme,InteractionTag,InteractionTagPrimary,InteractionTagSecondary,Avatar} from "@fluentui/react-components";
import {Star20Regular} from "@fluentui/react-icons";
const root=createRoot(document.getElementById("root"));
window.events=[];
function Example({row,col,circular}){
 const [selected,set]=React.useState(col===5);
 const [removed,remove]=React.useState(false);
 return removed?null:<InteractionTag style={{position:"absolute",left:8+140*col,top:8+48*row}}
 appearance={["filled","outline","brand"][row%3]} size={["medium","small","extra-small"][Math.floor(row/3)]}
 selected={selected} disabled={col===6} shape={circular?"circular":"rounded"}>
 <InteractionTagPrimary hasSecondaryAction={col!==1}
 onClick={()=>{set(!selected);events.push("main")}}
 icon={col===2||col===3?<Star20Regular style={{width:"1em",height:"1em"}}/>:undefined}
 media={col===4?<Avatar initials={row>=6?"D":"DS"}/>:undefined}
 secondaryText={(col===7||col===3)&&row<3?"Team":undefined}>Design</InteractionTagPrimary>
 {col!==1&&<InteractionTagSecondary aria-label="Remove Design" onClick={()=>{remove(true);events.push("remove")}}/>}
 </InteractionTag>
}
import variants from '../tokens/variants.json';


const studio={...webLightTheme,...variants.studio.tokens};
const themes=[webLightTheme,webDarkTheme,teamsLightTheme,teamsDarkTheme,teamsLightV21Theme,teamsDarkV21Theme,teamsHighContrastTheme,studio,{...studio,...variants.studioOcean.tokens}];
window.show=({scheme,dark,rtl,circular,id})=>root.render(
 <FluentProvider dir={rtl?"rtl":"ltr"} theme={scheme>=0?themes[scheme]:dark?webDarkTheme:webLightTheme} style={{height:432}} data-id={id}>
 {Array.from({length:9},(_,row)=>Array.from({length:8},(_,col)=>
 <Example key={id+"-"+row+"-"+col} row={row} col={col} circular={circular}/>))}
 </FluentProvider>);
