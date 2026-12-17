import React from "react";
import {createRoot} from "react-dom/client";
import {FluentProvider,webLightTheme,webDarkTheme,teamsLightTheme,teamsDarkTheme,teamsLightV21Theme,teamsDarkV21Theme,teamsHighContrastTheme,DataGrid,DataGridHeader,DataGridHeaderCell,DataGridBody,DataGridRow,DataGridCell,createTableColumn} from "@fluentui/react-components";
const items=[["Design","Mia","Ready"],["Assets","Tom","Pending"],["Export","Ana","Review"]];
const columnsFor=partial=>["File","Owner","Status"].map((columnId,i)=>createTableColumn({columnId,
 ...(partial&&i===1?{}:{compare:(a,b)=>a[i].localeCompare(b[i])}),renderHeaderCell:()=>columnId,renderCell:item=>item[i]}));
import variants from '../tokens/variants.json';
const studio={...webLightTheme,...variants.studio.tokens};
const themes=[webLightTheme,webDarkTheme,teamsLightTheme,teamsDarkTheme,teamsLightV21Theme,teamsDarkV21Theme,teamsHighContrastTheme,studio,{...studio,...variants.studioOcean.tokens}];
const root=createRoot(document.querySelector("#root"));
window.show=({traversal=false,partial,dark,rtl,single,id,appearance,subtle,mode,plain,staticHeader,resize=false,auto=true,scheme=+dark,swap=false,removed=false})=>root.render(
 <FluentProvider key={id} theme={themes[scheme]} dir={rtl?"rtl":"ltr"} style={{height:222}}>
 {traversal&&plain&&<button className="previous" style={{position:"absolute",left:140,top:185,width:110,height:32}}>Previous</button>}
 <div style={{position:"absolute",left:resize?80:20,top:resize?24:20,width:resize?600:584}}>
 <DataGrid resizableColumns={resize} resizableColumnsOptions={{autoFitColumns:auto}}
 columnSizingOptions={resize?{Owner:{defaultWidth:130,minWidth:80}}:undefined}
 focusMode={mode} selectionAppearance={appearance} subtleSelection={subtle} items={removed?items.filter(r=>r[0]!=="Assets"):items} columns={swap?[1,0,2].map(i=>columnsFor(partial)[i]):columnsFor(partial)} sortable={!staticHeader} getRowId={v=>v[0]} selectionMode={plain?undefined:single?"single":"multiselect"} aria-label="Files">
 <DataGridHeader><DataGridRow selectionCell={plain?undefined:{"aria-label":"All"}}>{({renderHeaderCell})=><DataGridHeaderCell>{renderHeaderCell()}</DataGridHeaderCell>}</DataGridRow></DataGridHeader>
 <DataGridBody>{({item,rowId})=><DataGridRow key={rowId} selectionCell={plain?undefined:{"aria-label":rowId}}>{({renderCell})=><DataGridCell>{renderCell(item)}</DataGridCell>}</DataGridRow>}</DataGridBody>
 </DataGrid></div>{traversal&&<button className="next" style={{position:"absolute",left:5,top:185,width:96,height:32}}>Next</button>}</FluentProvider>);
