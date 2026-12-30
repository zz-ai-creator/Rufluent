import React from 'react'
import {createRoot} from 'react-dom/client'
import {FluentProvider,webLightTheme,webDarkTheme,Table,TableHeader,TableBody,
  TableRow,TableHeaderCell,TableCell} from '@fluentui/react-components'

const rows = [['Draft','Ada','Today'],['Research notes','Grace','Monday']]
function Files({size}) {
  return <Table size={size} aria-label={size+' files'}>
    <TableHeader>
      <TableRow>
        <TableHeaderCell scope="col">File</TableHeaderCell>
        <TableHeaderCell scope="col">Owner</TableHeaderCell>
        <TableHeaderCell scope="col">Modified</TableHeaderCell>
      </TableRow>
    </TableHeader>
    <TableBody>
      {rows.map(row=><TableRow key={row[0]}>
        {row.map(value=><TableCell key={value}>{value}</TableCell>)}
      </TableRow>)}
    </TableBody>
  </Table>
}
createRoot(document.getElementById('app')).render(
  <FluentProvider theme={window.dark?webDarkTheme:webLightTheme}>
    <div className="files">
      {['medium','small','extra-small'].map(size=><Files key={size} size={size}/>)}
    </div>
  </FluentProvider>
)
