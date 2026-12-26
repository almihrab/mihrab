// The server knows Linux, not Android; the kernel underneath is the same.
Object.defineProperty(process, 'platform', { value: 'linux' });
