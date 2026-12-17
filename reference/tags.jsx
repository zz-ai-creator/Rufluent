import React from "react";
import {createRoot} from "react-dom/client";
import {FluentProvider,webLightTheme,webDarkTheme,teamsLightTheme,teamsDarkTheme,teamsLightV21Theme,teamsDarkV21Theme,teamsHighContrastTheme,Tag,TagGroup,Avatar} from "@fluentui/react-components";
import {Star20Regular} from "@fluentui/react-icons";
const root=createRoot(document.getElementById("root"));
function Topics({circular}){
 const [items,setItems]=React.useState(["Alpha","Beta","Gamma","Delta"]);
 return <TagGroup aria-label="Topics" dismissible onDismiss={(_,d)=>setItems(items.filter(v=>v!==d.value))}
 style={{position:"absolute",left:12,top:450,width:936}}>
 {items.map(name=><Tag key={name} value={name} disabled={name==="Beta"} shape={circular?"circular":"rounded"}>{name}</Tag>)}
 </TagGroup>
}
import variants from '../tokens/variants.json';


const studio={...webLightTheme,...variants.studio.tokens};
const themes=[webLightTheme,webDarkTheme,teamsLightTheme,teamsDarkTheme,teamsLightV21Theme,teamsDarkV21Theme,teamsHighContrastTheme,studio,{...studio,...variants.studioOcean.tokens}];
window.show=({scheme,dark,rtl,circular,groupOnly,id})=>root.render(
 <FluentProvider dir={rtl?"rtl":"ltr"} theme={scheme>=0?themes[scheme]:dark?webDarkTheme:webLightTheme} style={{height:504}} data-id={id}>
 <Topics key={id} circular={circular}/>
 {!groupOnly&&Array.from({length:9},(_,row)=>Array.from({length:8},(_,col)=>
 <Tag key={row+"-"+col} style={{position:"absolute",left:12+120*col,top:12+48*row}}
 appearance={["filled","outline","brand"][row%3]} size={["medium","small","extra-small"][Math.floor(row/3)]}
 dismissible={[1,3,5,6].includes(col)} selected={col===5} disabled={col===6}
 icon={col===2||col===3?<Star20Regular style={{width:"1em",height:"1em"}}/>:undefined}
 media={col===4?<Avatar initials={row>=6?"D":"DS"}/>:undefined} secondaryText={col===7&&row<3?"Team":undefined}
 shape={circular?"circular":"rounded"}>Design</Tag>))}
 </FluentProvider>);
