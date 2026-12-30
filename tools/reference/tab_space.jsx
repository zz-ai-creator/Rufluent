import React from 'react'
import {createRoot} from 'react-dom/client'
import {Button, FluentProvider, Tab, TabList, TabListProvider, webDarkTheme, webLightTheme} from '@fluentui/react-components'

const noop = () => {}
function Page() {
  const [reserve, toggle] = React.useReducer(value => !value, false)
  return <FluentProvider theme={window.dark ? webDarkTheme : webLightTheme}>
    <div style={{height:248, padding:16, boxSizing:'border-box', display:'flex', flexDirection:'column', alignItems:'flex-start', gap:12}}>
      <Button onClick={toggle}>Toggle reserve</Button>
      <TabList aria-label="Adjustable" defaultSelectedValue="inbox" reserveSelectedTabSpace={reserve}>
        <Tab value="inbox">Inbox</Tab>
        <Tab value="work">Workspaces</Tab>
        <Tab value="account">Account</Tab>
      </TabList>
      <TabList aria-label="Default" defaultSelectedValue="home">
        <Tab value="home">Home</Tab>
        <Tab value="subscriptions">Subscriptions</Tab>
      </TabList>
      <div role="tablist" aria-label="Context" style={{display:'flex'}}>
        <TabListProvider value={{appearance:'transparent', size:'medium', selectedValue:'daily',
          reserveSelectedTabSpace:reserve, onSelect:noop, onRegister:noop, onUnregister:noop,
          getRegisteredTabs:() => ({registeredTabs:{}})}}>
          <Tab value="daily">Daily</Tab>
          <Tab value="announcements">Announcements</Tab>
        </TabListProvider>
      </div>
    </div>
  </FluentProvider>
}
createRoot(document.getElementById('app')).render(<Page/>)
