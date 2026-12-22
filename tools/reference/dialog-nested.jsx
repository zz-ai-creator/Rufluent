import React from 'react'
import {createRoot} from 'react-dom/client'
import {Button, Dialog, DialogTrigger, DialogSurface, DialogBody, DialogTitle, DialogActions,
  FluentProvider, webLightTheme, webDarkTheme} from '@fluentui/react-components'

window.changes=[]
function layer(name) {
  return (_,data)=>window.changes.push([name,data.open,data.type])
}
createRoot(document.querySelector('main')).render(
  <FluentProvider theme={window.scheme==='dark'?webDarkTheme:webLightTheme}
    style={{display:'flex',padding:16, gap:16, minHeight:600,boxSizing:'border-box',alignItems:'start'}}>
    <Dialog onOpenChange={layer('First')}>
      <DialogTrigger disableButtonEnhancement><Button>Open</Button></DialogTrigger>
      <DialogSurface>
        <DialogBody>
          <DialogTitle>First</DialogTitle>
          <DialogActions>
            <Dialog onOpenChange={layer('Second')}>
              <DialogTrigger disableButtonEnhancement><Button>More</Button></DialogTrigger>
              <DialogSurface>
                <DialogBody>
                  <DialogTitle>Second</DialogTitle>
                  <DialogActions>
                    <DialogTrigger disableButtonEnhancement><Button>Back</Button></DialogTrigger>
                  </DialogActions>
                </DialogBody>
              </DialogSurface>
            </Dialog>
            <DialogTrigger disableButtonEnhancement><Button>Close</Button></DialogTrigger>
          </DialogActions>
        </DialogBody>
      </DialogSurface>
    </Dialog>
    <Button>After</Button>
  </FluentProvider>
)
