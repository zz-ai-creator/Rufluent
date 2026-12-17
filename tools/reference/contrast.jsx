import React from 'react'
import {createRoot} from 'react-dom/client'
import {FluentProvider,teamsHighContrastTheme,Button,Input,Select} from '@fluentui/react-components'

createRoot(document.querySelector('main')).render(
  <FluentProvider theme={teamsHighContrastTheme}
    style={{boxSizing:'border-box',height:328,display:'flex',flexDirection:'column',alignItems:'start',gap:16,padding:16}}>
    {[false,true].map(disabled=><React.Fragment key={String(disabled)}>
      <Button disabled={disabled} aria-label={disabled?'Locked':'Save'}>Save</Button>
      <Input disabled={disabled} style={{width:200}} aria-label={disabled?'Locked name':'Name'} defaultValue="Alex"/>
      <Select disabled={disabled} style={{width:200}} aria-label={disabled?'Locked mode':'Mode'}>
        <option>Auto</option><option>Manual</option>
      </Select>
    </React.Fragment>)}
  </FluentProvider>)
