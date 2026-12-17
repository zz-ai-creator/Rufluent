import React from "react";
import {createRoot} from "react-dom/client";
import {FluentProvider,webLightTheme,webDarkTheme,DataGrid,DataGridHeader,DataGridHeaderCell,DataGridBody,DataGridRow,DataGridCell,createTableColumn,TableCellActions,Button} from "@fluentui/react-components";
import {Edit20Regular,Copy20Regular,Delete20Regular} from "@fluentui/react-icons";
const icons=[Edit20Regular,Copy20Regular,Delete20Regular],labels=["Edit","Copy","Delete"];
const items=[["Design","Mia","Ready"],["Assets","Tom","Pending"],["Export","Ana","Review"]];
const columns=["File","Owner","Status"].map((columnId,i)=>createTableColumn({columnId,
 compare:(a,b)=>a[i].localeCompare(b[i]),renderHeaderCell:()=>columnId,renderCell:item=>i?item[i]:<>{item[i]}<TableCellActions visible>
 {icons.map((Icon,j)=><Button key={j} appearance="subtle" icon={<Icon/>} aria-label={labels[j]}
 disabled={item[0]==="Assets"&&j===1} onClick={e=>{e.stopPropagation();window.events.push(item[0]+labels[j])}}/>)}
 </TableCellActions></>}));
const root=createRoot(document.querySelector("#root"));
window.show=({dark,rtl,single,id,appearance,subtle,mode,plain,staticHeader,resize=false,auto=true})=>{window.events=[];root.render(
 <FluentProvider key={id} theme={dark?webDarkTheme:webLightTheme} dir={rtl?"rtl":"ltr"} style={{height:222}}>
 <div style={{position:"absolute",left:resize?80:20,top:resize?24:20,width:resize?600:584}}>
 <DataGrid resizableColumns={resize} resizableColumnsOptions={{autoFitColumns:auto}}
 columnSizingOptions={resize?{Owner:{defaultWidth:130,minWidth:80}}:undefined}
 focusMode={mode} selectionAppearance={appearance} subtleSelection={subtle} items={items} columns={columns} sortable={!staticHeader} getRowId={v=>v[0]} selectionMode={plain?undefined:single?"single":"multiselect"} aria-label="Files">
 <DataGridHeader><DataGridRow selectionCell={plain?undefined:{"aria-label":"All"}}>{({renderHeaderCell})=><DataGridHeaderCell>{renderHeaderCell()}</DataGridHeaderCell>}</DataGridRow></DataGridHeader>
 <DataGridBody>{({item,rowId})=><DataGridRow key={rowId} selectionCell={plain?undefined:{"aria-label":rowId}}>{({renderCell,columnId})=><DataGridCell focusMode={columnId==="File"?"group":"cell"}>{renderCell(item)}</DataGridCell>}</DataGridRow>}</DataGridBody>
 </DataGrid></div></FluentProvider>);
}
