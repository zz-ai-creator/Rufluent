import React,{useState} from 'react';
import {Button,Input,Textarea,Dropdown,Option,Combobox,Menu,MenuTrigger,MenuPopover,
 MenuList,MenuItem,Popover,PopoverTrigger,PopoverSurface,Slider,SpinButton,
 Tree,TreeItem,TreeItemLayout,DataGrid,DataGridHeader,DataGridHeaderCell,DataGridBody,
 DataGridRow,DataGridCell,createTableColumn,TabList,Tab} from '@fluentui/react-components';

const layers=Array.from({length:13},(_,i)=>({id:i,name:'Layer '+(i+1),detail:i%2?'Mask':'Image'}));
const columns=[['name','Layer name'],['detail','Type']].map(([key,title])=>createTableColumn({
 columnId:key,renderHeaderCell:()=>title,renderCell:item=>item[key]
}));
function NestedMenu(){
 return <Menu><MenuTrigger disableButtonEnhancement><Button style={{width:144}}>File menu</Button></MenuTrigger>
  <MenuPopover><MenuList><MenuItem secondaryContent="Ctrl+S">Save</MenuItem>
  <Menu><MenuTrigger disableButtonEnhancement><MenuItem>Export</MenuItem></MenuTrigger>
   <MenuPopover><MenuList><MenuItem>PNG</MenuItem><MenuItem>SVG</MenuItem></MenuList></MenuPopover>
  </Menu></MenuList></MenuPopover></Menu>
}
function Examples({page}){
 const [query,setQuery]=useState(''), [n,setN]=useState(36);
 if(page===0)return <>
  <div style={{display:'grid',gap:16}}>
   <Input aria-label="Name" defaultValue="Studio"/>
   <Textarea resize="none" style={{height:124}} aria-label="Description" placeholder="Enter a multiline description…"/>
   <div className="tools"><Slider aria-label="Opacity" value={n} onChange={(_,d)=>setN(d.value)} style={{width:222}}/>
    <SpinButton style={{width:144,minWidth:144}} aria-label="Opacity" min={0} max={100} value={n} onChange={(_,d)=>setN(d.value??n)}/></div>
  </div>
  <div style={{display:'grid',gap:18}}>
   <Combobox aria-label="Choose an asset" placeholder="Choose an asset" onChange={e=>setQuery(e.target.value)}
    onOptionSelect={()=>setQuery('')}>
    {['Studio','Sky','Ocean','Cloud'].filter(s=>s.toLowerCase().includes(query.toLowerCase())).map(s=><Option key={s}>{s}</Option>)}
   </Combobox>
   <Dropdown aria-label="Select layers" multiselect placeholder="Select layers">
    {['Face','Hair','Body'].map(s=><Option key={s}>{s}</Option>)}
   </Dropdown>
   <div className="tools"><NestedMenu/><Popover trapFocus><PopoverTrigger disableButtonEnhancement><Button style={{width:160}}>Show details</Button></PopoverTrigger>
    <PopoverSurface><strong>Preview quality</strong><p>This setting affects the live preview in the editor only.</p></PopoverSurface></Popover></div>
  </div>
 </>;
 return <><Tree aria-label="Objects" selectionMode="multiselect" defaultOpenItems={['Scene','Character']}>
 {Object.entries({Scene:['Studio','Camera','Light'],Character:['Head','Body']}).map(([name,children])=>
  <TreeItem key={name} value={name} itemType="branch"><TreeItemLayout>{name}</TreeItemLayout><Tree>
   {children.map(c=><TreeItem key={c} value={c} itemType="leaf"><TreeItemLayout>{c}</TreeItemLayout></TreeItem>)}
  </Tree></TreeItem>)}</Tree>
 <DataGrid items={layers} columns={columns} selectionMode="multiselect" getRowId={item=>item.id} size="small">
  <DataGridHeader><DataGridRow selectionCell={{'aria-label':'Select all'}}>{({renderHeaderCell})=><DataGridHeaderCell>{renderHeaderCell()}</DataGridHeaderCell>}</DataGridRow></DataGridHeader>
  <DataGridBody>{({item,rowId})=><DataGridRow key={rowId} selectionCell={{'aria-label':item.name}}>{({renderCell})=><DataGridCell>{renderCell(item)}</DataGridCell>}</DataGridRow>}</DataGridBody>
 </DataGrid></>;
}

export function Priority({dark,scale,exact}){
 const [page,setPage]=useState(0);
 return <section className="more" id="priority"><h2>P0 / P1 Interaction reference</h2>
 <TabList selectedValue={page} onTabSelect={(_,d)=>setPage(d.value)}><Tab value={0}>Inputs and overlays</Tab><Tab value={1}>Tree and data grid</Tab></TabList>
 <p>React Live example · Controls use regular size and are enabled. The table shows the first 13 rows. Check editing, drag and drop and long lists in the Slint Gallery.</p>
 <div id="priority-live" style={{display:'grid',gridTemplateColumns:page?'340px 536px':'388px 388px',gap:48,padding:24,alignItems:'start',overflow:'auto',background:'var(--colorNeutralBackground1)'}}>
  <Examples key={page} page={page}/></div>
 {Object.keys(captures).length>0 && <><h3>Gallery · Slint Native {scale}%</h3>
 <div className="scroll"><img alt="Slint capture" style={{width:960,imageRendering:exact?"pixelated":"auto"}} src={captures['priority-'+Number(dark)+'-'+page+'-'+scale]}/></div></>}
 </section>
}
