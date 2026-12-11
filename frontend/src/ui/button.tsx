import {clsx} from 'clsx'
import {twMerge} from 'tailwind-merge'
import type {ComponentProps} from 'react'
// shadcn-style reusable component with native accessible button semantics.
export function Button({className,...props}:ComponentProps<'button'>){return <button className={twMerge(clsx('inline-flex items-center justify-center gap-2 rounded-lg bg-teal-700 px-5 py-3 font-semibold text-white hover:bg-teal-800 disabled:opacity-50 disabled:cursor-not-allowed focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-teal-500',className))} {...props}/>}

