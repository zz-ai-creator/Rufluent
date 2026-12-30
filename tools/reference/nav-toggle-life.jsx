import React from 'react'
import {createRoot} from 'react-dom/client'
import {Button, FluentProvider, Nav, NavItem, SplitNavItem, webDarkTheme, webLightTheme} from '@fluentui/react-components'

function Sample() {
  const [shown, show] = React.useState(true)
  const [initial, setInitial] = React.useState(false)
  const [history, record] = React.useState('')
  function log(event, kind, code) {
    const button = event.currentTarget
    window.callbacks.push({
      kind, name: button.getAttribute('aria-label') || button.textContent,
      pressed: button.getAttribute('aria-pressed'), prevented: event.defaultPrevented,
      detail: event.detail
    })
    record(value => value + code)
  }
  return <FluentProvider theme={window.dark ? webDarkTheme : webLightTheme}
      style={{height:'100vh',display:'flex',flexDirection:'column',alignItems:'flex-start',gap:16,padding:20,boxSizing:'border-box'}}>
    <Button>Before</Button>
    <nav aria-label="Workspace" style={{width:240}}>
      <Nav defaultSelectedValue="H" onNavItemSelect={(event, data) => log(event, 'select', data.value)}>
        <NavItem value="H">Home</NavItem>
        <SplitNavItem navItem={{value:'B'}}
          actionButton={{'aria-label':'Open budget', onClick:event => log(event, 'actionClick', 'A')}}
          toggleButton={shown ? {
            'aria-label':'Pin budget', defaultChecked:initial,
            onClick:event => log(event, 'toggleClick', event.currentTarget.getAttribute('aria-pressed') === 'true' ? 'T-' : 'T+')
          } : null}>Budget</SplitNavItem>
      </Nav>
    </nav>
    <Button>After</Button>
    <Button onClick={() => show(value => !value)}>Toggle slot</Button>
    <Button onClick={() => setInitial(value => !value)}>Flip default</Button>
    <span id="history" data-shown={shown} data-default={initial}>Requests {history}.</span>
  </FluentProvider>
}
createRoot(document.getElementById('app')).render(<Sample/>)
