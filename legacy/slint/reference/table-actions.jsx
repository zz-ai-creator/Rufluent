import React from "react";
import {createRoot} from "react-dom/client";
import {FluentProvider,webLightTheme,webDarkTheme,Table,TableHeader,TableHeaderCell,TableBody,TableRow,TableCell,TableCellActions,Button} from "@fluentui/react-components";
import {Edit20Regular,Copy20Regular,Delete20Regular} from "@fluentui/react-icons";
const icons=[Edit20Regular,Copy20Regular,Delete20Regular];
const names=["Edit","Copy","Delete"];
function Files({flex,size,index}){
 const [selected,set]=React.useState("");
 return <div style={{position:"absolute",left:20,top:[16,208,372][index],width:520}}>
 <Table size={size} noNativeElements={flex}>
 <TableHeader><TableRow><TableHeaderCell>File</TableHeaderCell><TableHeaderCell>Owner</TableHeaderCell></TableRow></TableHeader>
 <TableBody>{["Design","Assets","Export"].map((id,row)=>
 <TableRow key={id} appearance={selected===id?"brand":"none"} onClick={()=>{window.log.push(id);set(id)}}>
 <TableCell>{id}<TableCellActions visible={row===1}>
 {icons.map((Icon,k)=><Button key={k} icon={<Icon/>} size={index===0?"medium":"small"} appearance="subtle" aria-label={names[k]}
 disabled={row===1&&k===1} onClick={e=>{e.stopPropagation();window.log.push(id+names[k])}}/>)}
 </TableCellActions></TableCell><TableCell>{["Mia","Tom","Ana"][row]}</TableCell>
 </TableRow>)}</TableBody></Table></div>;
}
const root=createRoot(document.querySelector("#root"));
window.show=({id,flex,dark,rtl})=>{
 window.log=[];
 root.render(<FluentProvider key={id} theme={dark?webDarkTheme:webLightTheme} dir={rtl?"rtl":"ltr"} style={{height:520}}>
 {["medium","small","extra-small"].map((size,index)=><Files key={size} {...{size,index,flex}}/>)}
 </FluentProvider>);
};
