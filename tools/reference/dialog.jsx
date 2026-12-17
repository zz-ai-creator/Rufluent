import React from 'react'
import {createRoot} from 'react-dom/client'
import {Button,Dialog,DialogTrigger,DialogSurface,DialogBody,DialogTitle,DialogContent,DialogActions,
  FluentProvider,webLightTheme,webDarkTheme} from '@fluentui/react-components'

window.changes=[]
createRoot(document.querySelector('main')).render(
  <FluentProvider theme={window.scheme==='dark'?webDarkTheme:webLightTheme}
    style={{padding:16,gap:16,display:'flex',alignItems:'start',minHeight:600,boxSizing:'border-box'}}>
    <Dialog onOpenChange={(_,data)=>window.changes.push([data.open,data.type])}>
      <DialogTrigger disableButtonEnhancement><Button>Open</Button></DialogTrigger>
      <DialogSurface>
        <DialogBody>
          <DialogTitle>Save changes?</DialogTitle>
          <DialogContent>Save your changes before closing.</DialogContent>
          <DialogActions>
            <DialogTrigger disableButtonEnhancement><Button>Cancel</Button></DialogTrigger>
            <DialogTrigger disableButtonEnhancement><Button appearance="primary">Save</Button></DialogTrigger>
          </DialogActions>
        </DialogBody>
      </DialogSurface>
    </Dialog>
    <Button>After</Button>
  </FluentProvider>)
