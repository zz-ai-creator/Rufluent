import React from 'react'
import {createRoot} from 'react-dom/client'
import {
  AppItem, AppItemStatic, FluentProvider, InfoButton, Nav, NavItem, Tab, TabList, Tag, TeachingPopover,
  TeachingPopoverTrigger, TeachingPopoverHeader, TeachingPopoverSurface, Tree, TreeItem, TreeItemLayout,
  webDarkTheme, webLightTheme,
} from '@fluentui/react-components'

const colors = {
  colorNeutralForeground2: '#ad167a',
  colorNeutralForeground2Link: '#5a41d0',
  colorNeutralForeground2Hover: '#006f59',
  colorNeutralForeground2Pressed: '#913413',
  colorNeutralForeground3: '#274ce7',
  colorNeutralForeground3Hover: '#d01122',
  colorNeutralForeground3Pressed: '#128c3e',
  colorNeutralForeground3Selected: '#89531a',
}

function Page({custom}) {
  const theme=window.dark?webDarkTheme:webLightTheme
  return <FluentProvider theme={custom?{...theme,...colors}:theme} style={{height:440}}>
    <button style={{position:'absolute',left:32,top:16,width:112,height:32}}
      onClick={()=>window.show(!custom)}>Theme</button>
    <div style={{position:'absolute',left:32,top:80,width:280}}>
      <Nav><AppItem>Calendar</AppItem><AppItemStatic>Workspace</AppItemStatic><NavItem value="inbox">Inbox</NavItem></Nav>
    </div>
    <TabList aria-label="Tabs" defaultSelectedValue="home" style={{position:'absolute',left:32,top:224}}>
      <Tab value="home">Home</Tab><Tab value="files">Files</Tab><Tab value="locked" disabled>Locked</Tab>
    </TabList>
    <div style={{position:'absolute',left:32,top:320,width:280}}>
      <Tree aria-label="Workspace">
        <TreeItem itemType="branch" value="work">
          <TreeItemLayout>Projects</TreeItemLayout>
          <Tree><TreeItem itemType="leaf" value="sub"><TreeItemLayout>Items</TreeItemLayout></TreeItem></Tree>
        </TreeItem>
        <TreeItem itemType="leaf" value="leaf"><TreeItemLayout>Archive</TreeItemLayout></TreeItem>
      </Tree>
    </div>
    <div style={{position:'absolute',left:400,top:80,display:'flex',gap:16}}>
      <Tag>Design</Tag><Tag appearance="outline">Finance</Tag><Tag disabled>Draft</Tag>
    </div>
    <div style={{position:'absolute',left:400,top:144,display:'flex'}}>
      <InfoButton aria-label="Details" info="Reports"/>
    </div>
    <div style={{position:'absolute',left:560,top:180}}>
      <TeachingPopover open positioning="below" trapFocus={false}>
        <TeachingPopoverTrigger><button>Guide</button></TeachingPopoverTrigger>
        <TeachingPopoverSurface aria-label="Guide">
          <TeachingPopoverHeader icon={<span style={{display:'flex',width:10,height:10,background:'currentColor'}}/>}
            dismissButton={{'aria-label':'Dismiss'}}>Sharing</TeachingPopoverHeader>
        </TeachingPopoverSurface>
      </TeachingPopover>
    </div>
  </FluentProvider>
}

const root=createRoot(document.getElementById('app'))
window.show=custom=>root.render(<Page custom={custom}/>)
