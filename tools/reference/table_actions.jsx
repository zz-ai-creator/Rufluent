import React from 'react'
import {createRoot} from 'react-dom/client'
import {FluentProvider,webLightTheme,webDarkTheme,Table,TableHeader,TableBody,
  TableRow,TableHeaderCell,TableCell,TableCellActions,Button} from '@fluentui/react-components'

function Files() {
  const [log, setLog] = React.useState('')
  return <>
    <Table aria-label="File actions">
      <TableHeader>
        <TableRow>
          <TableHeaderCell scope="col">File</TableHeaderCell>
          <TableHeaderCell scope="col">Owner</TableHeaderCell>
          <TableHeaderCell scope="col">Modified</TableHeaderCell>
        </TableRow>
      </TableHeader>
      <TableBody>
        <TableRow>
          <TableCell>Draft</TableCell><TableCell>Ada</TableCell>
          <TableCell>Today<TableCellActions>
            <Button appearance="subtle" size="small" onClick={()=>setLog(s=>s+'P')}>Pin</Button>
          </TableCellActions></TableCell>
        </TableRow>
        <TableRow>
          <TableCell>Research notes</TableCell><TableCell>Grace</TableCell>
          <TableCell>Monday<TableCellActions visible>
            <Button appearance="subtle" size="small" onClick={()=>setLog(s=>s+'S')}>Share</Button>
          </TableCellActions></TableCell>
        </TableRow>
      </TableBody>
    </Table>
    <div id="history">History {log}.</div>
  </>
}
createRoot(document.getElementById('app')).render(
  <FluentProvider theme={window.dark?webDarkTheme:webLightTheme}>
    <div className="files"><Files/></div>
  </FluentProvider>
)
