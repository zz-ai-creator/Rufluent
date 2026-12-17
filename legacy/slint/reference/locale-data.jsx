import React from 'react';
import {createRoot} from 'react-dom/client';
import {Accordion,AccordionItem,AccordionHeader,AccordionPanel,FluentProvider,webLightTheme,FlatTree,FlatTreeItem,TreeItemLayout,TreeItemPersonaLayout,Avatar,List,ListItem,
 Table,TableHeader,TableHeaderCell,TableRow,TableCell,TableCellLayout,TableBody,
 DataGrid,DataGridHeader,DataGridHeaderCell,DataGridRow,DataGridBody,DataGridCell,createTableColumn} from '@fluentui/react-components';

const labels=['文件名称','负责人','状态'];
const rows=[['README.md','林青','已同步'],['封面设计.png','Alex','待审核']];
const cell=(row,i)=><TableCellLayout description={i===0&&row===rows[0]?'项目说明':undefined}>{row[i]}</TableCellLayout>;
const columns=labels.map((columnId,i)=>createTableColumn({columnId,renderHeaderCell:()=>columnId,renderCell:r=>cell(r,i)}));
const box=(left,top,width)=>({position:'absolute',left,top,width});
createRoot(document.querySelector('#root')).render(<FluentProvider theme={webLightTheme} lang="zh-CN">
 <div style={box(16,370,240)}>
  <Accordion defaultOpenItems={["settings"]}><AccordionItem value="settings">
   <AccordionHeader>项目设置 Alpha</AccordionHeader>
   <AccordionPanel>已同步 3 个文件。</AccordionPanel>
  </AccordionItem></Accordion>
 </div>
 <div style={box(280,370,192)}>
  <Accordion defaultOpenItems={["folder"]}><AccordionItem value="folder">
   <AccordionHeader>工作区 Alpha 项目设置和同步选项</AccordionHeader>
   <AccordionPanel>同步到 Alpha 文件夹后自动保存 3 个文档。</AccordionPanel>
  </AccordionItem></Accordion>
 </div>
 <FluentProvider dir="rtl" lang="ar" style={box(16,470,240)}>
  <Accordion defaultOpenItems={["ar"]}><AccordionItem value="ar">
   <AccordionHeader>إعدادات المشروع Alpha</AccordionHeader>
   <AccordionPanel>تمت مزامنة 3 ملفات في مجلد Alpha على هذا الجهاز</AccordionPanel>
  </AccordionItem></Accordion>
 </FluentProvider>
 <FluentProvider dir="rtl" lang="zh-CN" style={box(280,470,192)}>
  <Accordion defaultOpenItems={["zh"]}><AccordionItem value="zh">
   <AccordionHeader>项目设置 Alpha</AccordionHeader>
   <AccordionPanel>已同步 3 个文件</AccordionPanel>
  </AccordionItem></Accordion>
 </FluentProvider>
 <div style={box(16,580,280)}>
  <Accordion defaultOpenItems={["breaks"]}>
   <AccordionItem value="breaks">
    <AccordionHeader><span>项目 Alpha<br/>同步 Beta</span></AccordionHeader>
    <AccordionPanel>上传 2 个文件<br/><br/>等待 Sync 完成</AccordionPanel>
   </AccordionItem>
   <AccordionItem value="after"><AccordionHeader>Next</AccordionHeader></AccordionItem>
  </Accordion>
 </div>
 <div style={box(16,12,256)}>
  <FlatTree aria-label="项目" openItems={['a']}>
   <FlatTreeItem itemType="branch" value="a" aria-level={1} aria-posinset={1} aria-setsize={1}><TreeItemLayout>项目 Alpha</TreeItemLayout></FlatTreeItem>
   <FlatTreeItem itemType="leaf" value="b" parentValue="a" aria-level={2} aria-posinset={1} aria-setsize={1}>
    <TreeItemPersonaLayout media={<Avatar name="林青" initials="林"/>} description="设计负责人">林青</TreeItemPersonaLayout>
   </FlatTreeItem>
  </FlatTree>
 </div>
 <div style={box(288,18,250)}><List aria-label="文档">
  {['最近使用的文档','Shared files','共享文件夹 Beta'].map((text,i)=><ListItem key={i} value={String(i+1)}>{text}</ListItem>)}
 </List></div>
 <div style={box(16,110,528)}><Table aria-label="文件">
  <TableHeader><TableRow>{labels.map(x=><TableHeaderCell key={x}>{x}</TableHeaderCell>)}</TableRow></TableHeader>
  <TableBody>{rows.map(r=><TableRow key={r[0]}>{r.map((x,i)=><TableCell key={i}>{cell(r,i)}</TableCell>)}</TableRow>)}</TableBody>
 </Table></div>
 <div style={box(16,234,528)}><DataGrid items={rows} columns={columns} aria-label="文件">
  <DataGridHeader><DataGridRow>{({renderHeaderCell})=><DataGridHeaderCell>{renderHeaderCell()}</DataGridHeaderCell>}</DataGridRow></DataGridHeader>
  <DataGridBody>{({item,rowId})=><DataGridRow key={rowId}>{({renderCell})=><DataGridCell>{renderCell(item)}</DataGridCell>}</DataGridRow>}</DataGridBody>
 </DataGrid></div>
</FluentProvider>);
