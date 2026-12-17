import React from "react";
import {createRoot} from "react-dom/client";
import {FluentProvider,webLightTheme,webDarkTheme,Table,TableHeader,TableHeaderCell,TableBody,TableRow,TableCell,TableSelectionCell,TableCellActions,Button} from "@fluentui/react-components";
import {Edit20Regular,Copy20Regular} from "@fluentui/react-icons";
function Files({flex}){
 const [selected,set]=React.useState([]);
 const [sort,order]=React.useState(0);
 const rows=["Design","Assets","Export"];
 if(sort)rows.sort((a,b)=>a.localeCompare(b)*sort);
 const toggle=name=>{if(name!=="Assets")set(s=>s.includes(name)?s.filter(v=>v!==name):[...s,name])};
 const all=selected.length===2;
 return <div style={{position:"absolute",left:20,top:20,width:520}}>
 <Table size="small" noNativeElements={flex} aria-label="Files">
 <TableHeader><TableRow>
 <TableSelectionCell checked={all?true:selected.length?"mixed":false} onClick={()=>set(all?[]:["Design","Export"])} checkboxIndicator={{"aria-label":"All"}}/>
 <TableHeaderCell sortable sortDirection={!sort?undefined:sort===1?"ascending":"descending"} onClick={()=>order(sort===1?-1:1)}>File</TableHeaderCell>
 <TableHeaderCell>Owner</TableHeaderCell>
 </TableRow></TableHeader>
 <TableBody>{rows.map(name=><TableRow key={name} onClick={()=>toggle(name)} aria-selected={selected.includes(name)} appearance={selected.includes(name)?"brand":"none"}>
 <TableSelectionCell subtle={name!=="Assets"} checked={selected.includes(name)} checkboxIndicator={{disabled:name==="Assets","aria-label":name}}/>
 <TableCell>{name}<TableCellActions>{[Edit20Regular,Copy20Regular].map((Icon,i)=>
 <Button key={i} size="small" appearance="subtle" icon={<Icon/>} aria-label={name+(i?"Copy":"Edit")} disabled={name==="Assets"&&i===0}
 onClick={e=>{e.stopPropagation();window.log.push(name+(i?"Copy":"Edit"))}}/>)}</TableCellActions></TableCell>
 <TableCell>{{Design:"Mia",Assets:"Tom",Export:"Ana"}[name]}</TableCell>
 </TableRow>)}</TableBody></Table></div>;
}
const root=createRoot(document.querySelector("#root"));
window.show=({id,dark,rtl,flex})=>{
 window.log=[];
 root.render(<FluentProvider key={id} theme={dark?webDarkTheme:webLightTheme} dir={rtl?"rtl":"ltr"} style={{height:180}}><Files flex={flex}/></FluentProvider>);
};
