import React from 'react'
import {createRoot} from 'react-dom/client'
import {Button, FluentProvider, Toolbar, ToolbarButton, ToolbarGroup, webLightTheme, webDarkTheme} from '@fluentui/react-components'

function Reentry() {
  const [stage, change] = React.useReducer(n => (n + 1) % 4, 0)
  return <FluentProvider theme={window.dark ? webDarkTheme : webLightTheme}>
    <Button onClick={change}>Before</Button>
    <Toolbar aria-label="Edit">
      <ToolbarGroup>
        <ToolbarButton>Copy</ToolbarButton>
        {stage !== 3 && <ToolbarButton disabled={stage === 1}>Paste</ToolbarButton>}
      </ToolbarGroup>
      <ToolbarButton>Undo</ToolbarButton>
    </Toolbar>
    <Button onClick={change}>After</Button>
  </FluentProvider>
}
createRoot(document.getElementById('app')).render(<Reentry/>)
