import React from "react";
import {createRoot} from "react-dom/client";
import {FluentProvider,webLightTheme,webDarkTheme,Table,TableHeader,TableHeaderCell,TableBody,TableRow,TableCell,createTableColumn,useTableFeatures,useTableColumnSizing_unstable} from "@fluentui/react-components";
const names=["File","Owner","Status"];
const columns=names.map(columnId=>createTableColumn({columnId}));
const items=[["Design","Mia","Ready"],["Assets","Tom","Pending"],["Export","Ana","Review"]];
const options={Owner:{defaultWidth:130,minWidth:80}};
function Example({auto}){
 const {tableRef,columnSizing_unstable:s}=useTableFeatures({columns,items},[
  useTableColumnSizing_unstable({autoFitColumns:auto,columnSizingOptions:options})]);
 return <div style={{position:"absolute",top:24,left:80,width:600}}>
 <Table ref={tableRef} {...s.getTableProps()} noNativeElements sortable>
 <TableHeader><TableRow>{names.map(name=><TableHeaderCell key={name} {...s.getTableHeaderCellProps(name)}
 onKeyDown={e=>{if(e.key==="F2")s.enableKeyboardMode(name)(e)}} onClick={()=>window.sorts++}>{name}</TableHeaderCell>)}</TableRow></TableHeader>
 <TableBody>{items.map(row=><TableRow key={row[0]}>{row.map((value,j)=><TableCell key={j} {...s.getTableCellProps(names[j])}>{value}</TableCell>)}</TableRow>)}</TableBody>
 </Table></div>;
}
const root=createRoot(document.querySelector("#root"));
window.show=({id,dark,rtl,auto})=>{
 window.sorts=0;
 root.render(<FluentProvider key={id} theme={dark?webDarkTheme:webLightTheme} dir={rtl?"rtl":"ltr"} style={{height:220}}><Example auto={auto}/></FluentProvider>);
};
