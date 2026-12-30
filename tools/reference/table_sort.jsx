import React from 'react'
import {createRoot} from 'react-dom/client'
import {FluentProvider, webLightTheme, webDarkTheme, Table, TableHeader, TableBody,
  TableRow, TableHeaderCell, TableCell} from '@fluentui/react-components'

const files = [['Draft','Grace','Today'],['Research notes','Ada','Monday']]
function SortedFiles() {
  const [order,setOrder]=React.useState({column:-1,descending:false})
  const direction=i=>i!==order.column?undefined:order.descending?'descending':'ascending'
  const choose=i=>setOrder({column:i,descending:direction(i)==='ascending'})
  const rows=files.slice()
  if(order.column>=0)rows.sort((a,b)=>a[order.column].localeCompare(b[order.column])*(order.descending?-1:1))
  return <Table sortable aria-label="Files">
    <TableHeader><TableRow>
      <TableHeaderCell scope="col" sortDirection={direction(0)} onClick={()=>choose(0)}>File</TableHeaderCell>
      <TableHeaderCell scope="col" sortDirection={direction(1)} onClick={()=>choose(1)}>Owner</TableHeaderCell>
      <TableHeaderCell scope="col" sortable={false}>Modified</TableHeaderCell>
    </TableRow></TableHeader>
    <TableBody>
      {rows.map(row=><TableRow key={row[0]}>
        {row.map(value=><TableCell key={value}>{value}</TableCell>)}
      </TableRow>)}
    </TableBody>
  </Table>
}
createRoot(document.getElementById('app')).render(
  <FluentProvider theme={window.dark?webDarkTheme:webLightTheme}>
    <div className="files"><SortedFiles/></div>
  </FluentProvider>
)
