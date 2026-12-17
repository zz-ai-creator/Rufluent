import React from "react";
import {createRoot} from "react-dom/client";
import {FluentProvider,webLightTheme,webDarkTheme,teamsLightTheme,teamsDarkTheme,teamsLightV21Theme,teamsDarkV21Theme,teamsHighContrastTheme,Table,TableHeader,TableHeaderCell,TableBody,TableRow,TableCell,TableCellLayout} from "@fluentui/react-components";
import {DocumentRegular} from "@fluentui/react-icons";
const rows=[["Design","Mia","Ready"],["Assets","Tom","Pending"],["Export","Ana","Review"]];
function Example({size,i,flex}){
 const [sort,set]=React.useState({col:-1,asc:true});
 const ordered=sort.col<0?rows:[...rows].sort((a,b)=>a[sort.col].localeCompare(b[sort.col])*(sort.asc?1:-1));
 return <div style={{position:"absolute",left:20,top:[16,208,372][i],width:600}}>
 <Table size={size} sortable noNativeElements={flex} aria-label={size}>
 <TableHeader><TableRow>{["File","Owner","Status"].map((name,col)=>
  <TableHeaderCell key={name} sortDirection={sort.col===col?(sort.asc?"ascending":"descending"):undefined}
    onClick={()=>set({col,asc:sort.col!==col||!sort.asc})}>{name}</TableHeaderCell>)}</TableRow></TableHeader>
 <TableBody>{ordered.map(row=><TableRow key={row[0]} appearance={row[0]==="Assets"?"brand":row[0]==="Export"?"neutral":"none"}>
 {row.map((value,j)=><TableCell key={j}><TableCellLayout appearance={j===0?"primary":undefined}
   media={j===0?<DocumentRegular/>:undefined} description={j===0&&row[0]==="Design"?"Updated today":undefined}>{value}</TableCellLayout></TableCell>)}
 </TableRow>)}</TableBody></Table>
 </div>;
}
import variants from '../tokens/variants.json';
const studio={...webLightTheme,...variants.studio.tokens};
const themes=[webLightTheme,webDarkTheme,teamsLightTheme,teamsDarkTheme,teamsLightV21Theme,teamsDarkV21Theme,teamsHighContrastTheme,studio,{...studio,...variants.studioOcean.tokens}];
const root=createRoot(document.querySelector("#root"));
window.show=({dark,rtl,flex,id,scheme=+dark})=>root.render(<FluentProvider key={id} theme={themes[scheme]} dir={rtl?"rtl":"ltr"} style={{height:520}}>
 {["medium","small","extra-small"].map((size,i)=><Example key={size} {...{size,i,flex}}/>)}
</FluentProvider>);
