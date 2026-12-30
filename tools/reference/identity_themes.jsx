import React from 'react'
import {createRoot} from 'react-dom/client'
import {Avatar, AvatarGroup, AvatarGroupItem, Badge, Button, CounterBadge, FluentProvider,
  Persona, webDarkTheme, webLightTheme} from '@fluentui/react-components'

const standard = window.dark ? webDarkTheme : webLightTheme
const custom = {
  ...standard,
  colorNeutralForeground3: '#24104c',
  colorNeutralBackground6: '#d5ecfd',
  colorNeutralForegroundStaticInverted: '#ecfbd3',
  colorBrandBackgroundStatic: '#7c2434',
  colorPaletteBlueForeground2: '#552048',
  colorPaletteBlueBackground2: '#f3bcdf',
  colorBrandBackground: '#994a00',
  colorNeutralForegroundOnBrand: '#ffffc4',
  colorPaletteRedBackground3: '#383487',
  colorPaletteGreenForeground3: '#296e43',
  colorPaletteGreenBorder2: '#7827a1',
  colorPaletteRedForeground1: '#652345',
  colorPaletteRedBackground1: '#f9d29d',
  colorPaletteRedBorder1: '#953220',
  colorPaletteYellowForeground2: '#9450ba'
}
const row = {display:'flex',alignItems:'center',gap:12}

function Demo() {
  const [active, setActive] = React.useState(true)
  return <FluentProvider theme={active ? custom : standard} style={{height:248}}>
    <div style={{display:'flex',flexDirection:'column',gap:20,padding:16}}>
      <Button onClick={() => setActive(v => !v)}>Change palette</Button>
      <div style={row}>
        <Avatar name="Ada Lovelace"/>
        <Avatar name="Bob King" color="brand"/>
        <Avatar name="Ella Webb" color="blue"/>
        <FluentProvider theme={webLightTheme} style={row}>
          <Avatar name="Jan Liu" color="brand"/>
          <Badge>Nested</Badge>
        </FluentProvider>
      </div>
      <div style={row}>
        <Badge>Brand</Badge>
        <CounterBadge count={7} color="danger"/>
        <Badge appearance="outline" color="success">Ready</Badge>
        <Badge appearance="tint" color="danger">Alert</Badge>
        <Badge appearance="ghost" color="warning">Wait</Badge>
      </div>
      <div style={row}>
        <AvatarGroup aria-label="Readers">
          <AvatarGroupItem name="Chris Park" color="blue"/>
          <AvatarGroupItem name="Joe Lake" color="brand"/>
        </AvatarGroup>
        <Persona name="Joy Lane" avatar={{'aria-label':'Joy Lane'}}/>
      </div>
    </div>
  </FluentProvider>
}
createRoot(document.getElementById('app')).render(<Demo/>)
