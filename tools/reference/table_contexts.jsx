import React from 'react'
import {createRoot} from 'react-dom/client'
import {FluentProvider,webLightTheme,webDarkTheme,Table,TableHeader,TableBody,
  TableRow,TableHeaderCell,TableCell} from '@fluentui/react-components'

const rows = [['Draft','Ada','Today'],['Research notes','Grace','Monday']]
import {TableContextProvider, TableHeaderContextProvider, ColumnIdContextProvider,
  TableRowIdContextProvider, useColumnIdContext, useTableRowIdContext} from '@fluentui/react-table'

function Value(){
  const row=useTableRowIdContext()
  const column=useColumnIdContext()
  return <TableCell>{rows.find(values=>values[0]===row)[['file','owner','modified'].indexOf(column)]}</TableCell>
}

function Files({size}) {
  return <Table aria-label={size+' files'}>
    <TableContextProvider value={{size,sortable:false,noNativeElements:false}}>
      <thead>
        <TableHeaderContextProvider value="">
          <TableRow>
            <TableHeaderCell scope="col">File</TableHeaderCell>
            <TableHeaderCell scope="col">Owner</TableHeaderCell>
            <TableHeaderCell scope="col">Modified</TableHeaderCell>
          </TableRow>
        </TableHeaderContextProvider>
      </thead>
      <TableBody>
        {rows.map(([row])=><TableRowIdContextProvider value={row} key={row}>
          <TableRow>
            {['file','owner','modified'].map(id=><ColumnIdContextProvider key={id} value={id}>
              <Value/>
            </ColumnIdContextProvider>)}
          </TableRow>
        </TableRowIdContextProvider>)}
      </TableBody>
    </TableContextProvider>
  </Table>
}
createRoot(document.getElementById('app')).render(
  <FluentProvider theme={window.dark?webDarkTheme:webLightTheme}>
    <div className="files">
      {['medium','small','extra-small'].map(size=><Files key={size} size={size}/>)}
    </div>
  </FluentProvider>
)
