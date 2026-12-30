import React from 'react'
import {createRoot} from 'react-dom/client'
import {Button,DataGrid,DataGridBody,DataGridHeader,DataGridRow,DataGridCell,DataGridHeaderCell,
  createTableColumn,FluentProvider,webLightTheme,webDarkTheme} from '@fluentui/react-components'

const items=window.mode==='accepted'
  ? [['Draft','Grace','Today'],['Research notes','Ada','Monday'],['Invoices','Ada','Friday']]
  : [['Draft','Ada','Today'],['Research notes','Grace','Monday'],['Invoices','Alan','Friday']]
const columns=['File','Owner','Modified'].map((name,index)=>createTableColumn({
  columnId:name,renderHeaderCell:()=>name,renderCell:row=>row[index],
  ...(index<2?{compare:(a,b)=>a[index].localeCompare(b[index],'en')}:{})
}))
function Files(){
  const [history,setHistory]=React.useState('')
  const [accepted,setAccepted]=React.useState({sortColumn:undefined,sortDirection:'ascending'})
  const sort=(_,data)=>{
    setHistory(log=>log+'['+data.sortColumn+(data.sortDirection==='ascending'?'+':'-')+']')
    if(window.mode==='accepted')setAccepted(data)
  }
  const initial=window.mode==='initial'?{sortColumn:'Owner',sortDirection:'descending'}:undefined
  const locked=window.mode==='locked'?{sortColumn:'File',sortDirection:'ascending'}:undefined
  return <FluentProvider theme={window.dark?webDarkTheme:webLightTheme}>
    <div style={{display:'flex',flexDirection:'column',alignItems:'flex-start',padding:20,gap:16}}>
      <Button>Before</Button>
      <DataGrid sortable defaultSortState={initial} sortState={window.mode==='accepted'?accepted:locked} onSortChange={sort}
        style={{width:'100%'}} items={items} columns={columns} aria-label="Files" getRowId={row=>row[0]}>
        <DataGridHeader><DataGridRow>
          {({renderHeaderCell})=><DataGridHeaderCell>{renderHeaderCell()}</DataGridHeaderCell>}
        </DataGridRow></DataGridHeader>
        <DataGridBody>{({item,rowId})=><DataGridRow key={rowId}>
          {({renderCell})=><DataGridCell>{renderCell(item)}</DataGridCell>}
        </DataGridRow>}</DataGridBody>
      </DataGrid>
      <Button>After</Button>
      <span id="history">Requests {history}.</span>
    </div>
  </FluentProvider>
}
createRoot(document.getElementById('app')).render(<Files/>)
