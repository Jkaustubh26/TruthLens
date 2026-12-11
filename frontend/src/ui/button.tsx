import type {ComponentProps} from 'react'
import {Button as ShadcnButton} from '@/components/ui/button'
import {cn} from '@/lib/utils'
// Preserve TruthLens branding while using the registry-supplied shadcn Button.
export function Button({className,...props}:ComponentProps<typeof ShadcnButton>){
  return <ShadcnButton className={cn('h-11 rounded-lg px-5 font-semibold cursor-pointer disabled:cursor-not-allowed',className)} {...props}/>
}
