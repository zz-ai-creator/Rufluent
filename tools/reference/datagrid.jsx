import React from 'react'
import {createRoot} from 'react-dom/client'
import {Button,DataGrid,DataGridBody,DataGridHeader,DataGridRow,DataGridCell,DataGridHeaderCell,
  createTableColumn,FluentProvider,webLightTheme,webDarkTheme} from '@fluentui/react-components'

const items=[['Draft','Ada','Today'],['Research notes','Grace','Monday'],['Invoices','Alan','Friday']]
const columns=['File','Owner','Modified'].map((name,index)=>createTableColumn({
  columnId:name,renderHeaderCell:()=>name,renderCell:row=>row[index]
}))
function Files(){
  const controlled=window.selection==='controlled'
  const mode=controlled?'multiselect':window.selection
  const [history,setHistory]=React.useState('')
  const select=(_,data)=>setHistory(log=>log+'['+[...data.selectedItems].join(',')+']')
  const indicator=label=>mode?{[mode==='multiselect'?'checkboxIndicator':'radioIndicator']:{'aria-label':label}}:undefined
  return <FluentProvider theme={window.dark?webDarkTheme:webLightTheme}>
    <div style={{display:'flex',flexDirection:'column',alignItems:'flex-start',padding:20,gap:16}}>
      <Button>Before</Button>
      <DataGrid selectedItems={controlled?new Set(['Draft']):undefined} selectionMode={mode} onSelectionChange={select} size={window.density} style={window.intrinsic?{}:{width:window.narrow?228:'100%'}} items={items} columns={columns} aria-label="Files" getRowId={row=>row[0]}>
        <DataGridHeader><DataGridRow selectionCell={mode==='single'?{}:indicator('All files')}>
          {({renderHeaderCell})=><DataGridHeaderCell>{renderHeaderCell()}</DataGridHeaderCell>}
        </DataGridRow></DataGridHeader>
        <DataGridBody>{({item,rowId})=><DataGridRow key={rowId} selectionCell={indicator('Select '+item[0])}>
          {({renderCell})=><DataGridCell>{renderCell(item)}</DataGridCell>}
        </DataGridRow>}</DataGridBody>
      </DataGrid>
      <Button>After</Button>
      {mode&&<span id="history">Requests {history}.</span>}
    </div>
  </FluentProvider>
}
createRoot(document.getElementById('app')).render(<Files/>)
