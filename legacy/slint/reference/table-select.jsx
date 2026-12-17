import React from "react";
import {createRoot} from "react-dom/client";
import {FluentProvider,webLightTheme,webDarkTheme,Table,TableHeader,TableHeaderCell,TableBody,TableRow,TableCell,TableSelectionCell} from "@fluentui/react-components";
const data=["Design","Assets","Export"];
function Example({size,i,flex,single}){
 const [selected,set]=React.useState([]);
 const [sort,order]=React.useState(0);
 const visible=sort===0?data:[...data].sort((a,b)=>a.localeCompare(b)*sort);
 const toggle=name=>set(s=>single?[name]:s.includes(name)?s.filter(v=>v!==name):[...s,name]);
 const all=selected.length===3;
 const type=single?"radio":"checkbox";
 return <div style={{position:"absolute",left:20+320*Number(single),top:[16,208,380][i],width:280}}>
 <Table size={size} noNativeElements={flex} aria-label={size+type}>
 <TableHeader><TableRow>
 <TableSelectionCell type={type} invisible={single} checked={all?true:selected.length?"mixed":false}
  onClick={()=>!single&&set(all?[]:data)} checkboxIndicator={{"aria-label":"Select all"}}/>
 <TableHeaderCell sortable sortDirection={!sort?undefined:sort===1?"ascending":"descending"} onClick={()=>order(sort===1?-1:1)}>File</TableHeaderCell>
 </TableRow></TableHeader>
 <TableBody>{visible.map(name=><TableRow key={name} onClick={()=>toggle(name)} aria-selected={selected.includes(name)} appearance={selected.includes(name)?"brand":"none"}>
 <TableSelectionCell type={type} subtle={i===1} checked={selected.includes(name)}
  {...(single?{radioIndicator:{"aria-label":name}}:{checkboxIndicator:{"aria-label":name}})}/>
 <TableCell>{name}</TableCell>
 </TableRow>)}</TableBody></Table>
 </div>;
}
const root=createRoot(document.querySelector("#root"));
window.show=({dark,rtl,flex,id})=>root.render(<FluentProvider key={id} theme={dark?webDarkTheme:webLightTheme} dir={rtl?"rtl":"ltr"} style={{height:560}}>
 {["medium","small","extra-small"].flatMap((size,i)=>[false,true].map(single=><Example key={size+single} {...{size,i,flex,single}}/>))}
</FluentProvider>);
