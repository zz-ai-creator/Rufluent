import React from 'react'
import {createRoot} from 'react-dom/client'
import {FluentProvider,webLightTheme,webDarkTheme,List,ListItem,Tree,TreeItem,TreeItemLayout,TreeItemPersonaLayout,
  Table,TableBody,TableRow,TableSelectionCell,TableCell,DataGrid,DataGridBody,DataGridRow,DataGridCell,
  createTableColumn} from '@fluentui/react-components'

const custom={spacingHorizontalS:'14px',spacingVerticalS:'11px'}
const items=['Tasks']
const columns=[createTableColumn({columnId:'name',renderCell:item=>item})]
function Grid({mode}){
  const multi=mode==='multiselect'
  const selectionCell={[multi?'checkboxIndicator':'radioIndicator']:{'aria-label':'Tasks'}}
  return <DataGrid aria-label={multi?'Multiple':'Single'} items={items} columns={columns} getRowId={v=>v} selectionMode={mode}>
    <DataGridBody>{({item,rowId})=><DataGridRow key={rowId} selectionCell={selectionCell}>
      {({renderCell})=><DataGridCell>{renderCell(item)}</DataGridCell>}
    </DataGridRow>}</DataGridBody>
  </DataGrid>
}
function Page(){
  const [step,next]=React.useReducer(n=>(n+1)%4,0)
  const base=window.dark?webDarkTheme:webLightTheme
  return <FluentProvider theme={step===1||step===2?{...base,...custom}:base} dir={step>=2?'rtl':'ltr'}
      style={{display:'flex',flexDirection:'column',gap:16,height:'100vh',padding:'16px 40px',boxSizing:'border-box'}}>
    <button style={{width:96,height:32,alignSelf:'center'}} onClick={next}>Next</button>
    <List aria-label="Colors" selectionMode="multiselect"><ListItem value="Amber">Amber</ListItem></List>
    <Tree aria-label="Files" selectionMode="multiselect">
      <TreeItem itemType="leaf" value="Draft"><TreeItemLayout>Draft</TreeItemLayout></TreeItem>
    </Tree>
    <Tree aria-label="People" selectionMode="single">
      <TreeItem itemType="leaf" value="Ada">
        <TreeItemPersonaLayout media={<span style={{display:'block',width:18,height:18,background:'#5880ad'}}/>}>Ada</TreeItemPersonaLayout>
      </TreeItem>
    </Tree>
    <Table aria-label="Documents">
      <TableBody>
        <TableRow><TableSelectionCell checkboxIndicator={{'aria-label':'Notes'}}/><TableCell>Notes</TableCell></TableRow>
        <TableRow><TableSelectionCell radioIndicator={{'aria-label':'Invoices'}} type="radio"/><TableCell>Invoices</TableCell></TableRow>
      </TableBody>
    </Table>
    <Grid mode="multiselect"/>
    <Grid mode="single"/>
  </FluentProvider>
}
createRoot(document.getElementById('app')).render(<Page/>)
