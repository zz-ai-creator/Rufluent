import React from 'react'
import {createRoot} from 'react-dom/client'
import {Button, FluentProvider, webDarkTheme, webLightTheme, Link,
  CompoundButton, Breadcrumb, BreadcrumbItem, BreadcrumbButton, BreadcrumbDivider} from '@fluentui/react-components'

const colors = {
  '--colorNeutralForeground2': '#543182',
  '--colorNeutralForeground2Hover': '#267036',
  '--colorNeutralForeground2Pressed': '#911952',
  '--colorNeutralForeground2BrandHover': '#087687',
  '--colorNeutralForeground2BrandPressed': '#712861',
  '--colorNeutralForegroundOnBrand': '#ffed91',
  '--colorNeutralForegroundDisabled': '#93722b',
  '--colorBrandForegroundLink': '#954528',
  '--colorBrandForegroundLinkHover': '#257938',
  '--colorBrandForegroundLinkPressed': '#721f76',
  '--colorNeutralForeground2Link': '#395f89',
  '--colorNeutralForeground2LinkHover': '#982035',
  '--colorNeutralForeground2LinkPressed': '#683d12',
  '--colorStrokeFocus2': '#ab37c3',
}
const column = {display:'flex',flexDirection:'column',alignItems:'flex-start',gap:16}
const mark = <svg width="1em" height="1em" viewBox="0 0 16 16"><path fill="currentColor" d="M2 2H14V14H2Z"/></svg>

function Commands(){
  const [custom,setCustom] = React.useState(true)
  return <FluentProvider theme={window.dark?webDarkTheme:webLightTheme}
    style={{height:'100vh',boxSizing:'border-box',padding:16,...column}}>
    <Button onClick={()=>setCustom(!custom)}>Change palette</Button>
    <div style={{display:'flex',gap:24,...(custom?colors:{})}}>
      <div style={{...column,width:104}}>
        <Link href="#read">Read</Link>
        <Link>Show</Link>
        <Link href="#terms" appearance="subtle">Terms</Link>
        <Link appearance="subtle" inline>Policy</Link>
        <Link href="#closed" disabled>Closed</Link>
        <Link disabledFocusable>Blocked</Link>
      </div>
      <div style={column}>
        <div style={{display:'flex',flexWrap:'wrap',gap:12,width:432}}>
          <CompoundButton aria-label="Create" appearance="secondary" secondaryContent="New file">Create</CompoundButton>
          <CompoundButton aria-label="Share" appearance="primary" secondaryContent="By email">Share</CompoundButton>
          <CompoundButton aria-label="Save" appearance="outline" secondaryContent="As draft">Save</CompoundButton>
          <CompoundButton aria-label="Reply" appearance="subtle" secondaryContent="Reply all">Reply</CompoundButton>
          <CompoundButton aria-label="View" appearance="transparent" secondaryContent="Full size">View</CompoundButton>
          <CompoundButton aria-label="Denied" appearance="primary" secondaryContent="No access" disabled>Denied</CompoundButton>
        </div>
        <Breadcrumb aria-label="Pages">
          <BreadcrumbItem>Workspace</BreadcrumbItem>
          <BreadcrumbDivider/>
          <BreadcrumbItem><BreadcrumbButton href="#folder">Folder</BreadcrumbButton></BreadcrumbItem>
          <BreadcrumbDivider/>
          <BreadcrumbItem><BreadcrumbButton current icon={mark}>Page</BreadcrumbButton></BreadcrumbItem>
        </Breadcrumb>
        <Breadcrumb size="small" aria-label="Files">
          <BreadcrumbItem><BreadcrumbButton>Home</BreadcrumbButton></BreadcrumbItem>
          <BreadcrumbDivider/>
          <BreadcrumbItem><BreadcrumbButton href="#file" current>File</BreadcrumbButton></BreadcrumbItem>
        </Breadcrumb>
      </div>
    </div>
  </FluentProvider>
}
createRoot(document.getElementById('app')).render(<Commands/>)
