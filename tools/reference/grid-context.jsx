import React from 'react'
import {createRoot} from 'react-dom/client'
import {FluentProvider,webLightTheme,webDarkTheme,Button,TableContextProvider,DataGridContextProvider,DataGridCell} from '@fluentui/react-components'
function Scope({mode,children}){
  return <DataGridContextProvider value={{focusMode:mode,resizableColumns:false,columnSizing_unstable:{}}}>{children}</DataGridContextProvider>
}
function Page(){
  const [rows,toggle]=React.useReducer(x=>!x,false)
  return <FluentProvider theme={window.dark?webDarkTheme:webLightTheme}>
    <div style={{padding:20,display:'flex',flexDirection:'column',alignItems:'flex-start',gap:12}}>
      <Button onClick={toggle}>Toggle cells</Button>
      <div role="grid" aria-label="Files">
        <div role="row" id="host" style={{display:'flex',width:360}}>
          <TableContextProvider value={{noNativeElements:true,size:'medium',sortable:false}}>
            <Scope mode={rows?'row':'cell'}>
              <DataGridCell>Draft</DataGridCell>
              <Scope mode="cell"><DataGridCell>Ada</DataGridCell></Scope>
              <DataGridCell>Today</DataGridCell>
            </Scope>
          </TableContextProvider>
        </div>
      </div>
      <Button>After</Button>
    </div>
  </FluentProvider>
}
createRoot(document.getElementById('app')).render(<Page/>)
