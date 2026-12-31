import React from 'react'
import {createRoot} from 'react-dom/client'
import {FluentProvider,webLightTheme,webDarkTheme,Table,TableHeader,TableHeaderCell,TableBody,TableRow,TableCell,
  DataGrid,DataGridHeader,DataGridHeaderCell,DataGridBody,DataGridRow,DataGridCell,
  createTableColumn} from '@fluentui/react-components'

const custom={spacingHorizontalS:'14px',spacingHorizontalXS:'10px',spacingVerticalXXS:'5px'}
const items=[['Plan','Today']]
const columns=['Title','Date'].map((name,index)=>createTableColumn({
  columnId:name,renderHeaderCell:()=>name,renderCell:row=>row[index],
  ...(index===0?{compare:(a,b)=>a[0].localeCompare(b[0],'en')}:{})
}))
function Page(){
  const [step,next]=React.useReducer(n=>(n+1)%4,0)
  const base=window.dark?webDarkTheme:webLightTheme
  return <FluentProvider theme={step===1||step===2?{...base,...custom}:base} dir={step>=2?'rtl':'ltr'}
      style={{display:'flex',flexDirection:'column',gap:16,height:'100vh',padding:'16px 40px',boxSizing:'border-box'}}>
    <button style={{width:96,height:32,alignSelf:'center'}} onClick={next}>Next</button>
    <Table aria-label="Files" sortable>
      <TableHeader>
        <TableRow>
          <TableHeaderCell sortDirection="ascending">File</TableHeaderCell>
          <TableHeaderCell sortable={false}>Owner</TableHeaderCell>
        </TableRow>
      </TableHeader>
      <TableBody>
        <TableRow><TableCell>Notes</TableCell><TableCell>Ada</TableCell></TableRow>
      </TableBody>
    </Table>
    <DataGrid aria-label="Tasks" sortable sortState={{sortColumn:'Title',sortDirection:'descending'}}
        items={items} columns={columns} getRowId={row=>row[0]}>
      <DataGridHeader><DataGridRow>
        {({renderHeaderCell})=><DataGridHeaderCell>{renderHeaderCell()}</DataGridHeaderCell>}
      </DataGridRow></DataGridHeader>
      <DataGridBody>{({item,rowId})=><DataGridRow key={rowId}>
        {({renderCell})=><DataGridCell>{renderCell(item)}</DataGridCell>}
      </DataGridRow>}</DataGridBody>
    </DataGrid>
  </FluentProvider>
}
createRoot(document.getElementById('app')).render(<Page/>)
