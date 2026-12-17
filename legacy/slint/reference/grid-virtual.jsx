import React from "react";
import {createRoot} from "react-dom/client";
import {FluentProvider,webLightTheme,webDarkTheme,teamsLightTheme,teamsDarkTheme,teamsLightV21Theme,teamsDarkV21Theme,teamsHighContrastTheme,DataGrid,DataGridHeader,DataGridHeaderCell,DataGridBody,DataGridRow,DataGridCell,TableCellLayout,createTableColumn} from "@fluentui/react-components";
const items=Array.from({length:24},(_,k)=>['File '+(k+1),['Mia','Tom','Ana'][(k+1)%3],'Ready']);
const columnsFor=partial=>["File","Owner","Status"].map((columnId,i)=>createTableColumn({columnId,
 ...(partial&&i===1?{}:{compare:(a,b)=>a[i].localeCompare(b[i])}),renderHeaderCell:()=>columnId,renderCell:item=>item[i]}));
import variants from '../tokens/variants.json';
const studio={...webLightTheme,...variants.studio.tokens};
const themes=[webLightTheme,webDarkTheme,teamsLightTheme,teamsDarkTheme,teamsLightV21Theme,teamsDarkV21Theme,teamsHighContrastTheme,studio,{...studio,...variants.studioOcean.tokens}];
const root=createRoot(document.querySelector("#root"));
window.show=({scheme,rtl,size,id,details})=>root.render(
 <FluentProvider key={id} theme={themes[scheme]} dir={rtl?'rtl':'ltr'} style={{height:440}}>
 <div style={{position:'absolute',left:20,top:20,width:584,height:400,overflow:'hidden'}}>
 <DataGrid items={items} columns={columnsFor(false)} getRowId={v=>v[0]} size={size} selectionMode="single" aria-label="Files">
 <DataGridHeader><DataGridRow selectionCell={{'aria-label':'All'}}>{({renderHeaderCell})=><DataGridHeaderCell>{renderHeaderCell()}</DataGridHeaderCell>}</DataGridRow></DataGridHeader>
 <DataGridBody>{({item,rowId})=><DataGridRow key={rowId} selectionCell={{'aria-label':rowId}}>{({renderCell})=><DataGridCell>{details && items.indexOf(item)%3===0 && renderCell(item)===item[0]?<TableCellLayout description="Shared">{item[0]}</TableCellLayout>:renderCell(item)}</DataGridCell>}</DataGridRow>}</DataGridBody>
 </DataGrid></div></FluentProvider>);
