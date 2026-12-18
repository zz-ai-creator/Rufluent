import React from 'react'
import {createRoot} from 'react-dom/client'
import {FluentProvider, Button, Tooltip, webLightTheme, webDarkTheme} from '@fluentui/react-components'

window.events = []
function record(label) {
  return (_, data) => window.events.push([label, data.visible])
}
createRoot(document.querySelector('main')).render(
  <FluentProvider theme={window.scheme === 'dark' ? webDarkTheme : webLightTheme}
    style={{height:240,display:'flex',alignItems:'center',justifyContent:'center',gap:16}}>
    <Tooltip content="Save changes" relationship="description" onVisibleChange={record('Save')}>
      <Button>Save</Button>
    </Tooltip>
    <Tooltip content="Copy link" relationship="label" appearance="inverted" positioning="below-start"
      onVisibleChange={record('Copy')}>
      <Button>Copy</Button>
    </Tooltip>
    <Tooltip content="More information" relationship="inaccessible" showDelay={100} hideDelay={150}
      onVisibleChange={record('Info')}>
      <Button>Info</Button>
    </Tooltip>
    <Button>After</Button>
  </FluentProvider>
)
