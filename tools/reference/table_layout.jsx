import React from 'react'
import {createRoot} from 'react-dom/client'
import {FluentProvider,webLightTheme,webDarkTheme,Table,TableHeader,TableBody,
  TableRow,TableHeaderCell,TableCell,TableCellLayout,Avatar} from '@fluentui/react-components'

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
        {row.map((value,column)=><TableCell key={value}>
          <TableCellLayout appearance={column===0?'primary':undefined} truncate={column===0}
            media={window.avatars&&column===2?<Avatar name={row[1]} size={row[1]==='Grace'?16:undefined}/>:column===1?<svg aria-hidden="true" width="1em" height="1em" viewBox="0 0 20 20"><path fill="currentColor" d="M6 2H14V10H6ZM2 12H18V18H2Z"/></svg>:column===0?<svg aria-hidden="true" width="1em" height="1em" viewBox="0 0 24 24"><path fill="currentColor" d="M4 3H14L20 9V21H4Z"/></svg>:undefined}
            description={column===0?'Document':undefined}>{value}</TableCellLayout>
        </TableCell>)}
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
