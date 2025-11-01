# INSTRUCTIONS: Update DebateAndLearnAI/frontend/index.html

## Step 1: Add this at the VERY TOP of your `<script>` section

```javascript
// ========== LOGIN CHECK (ADD THIS AT TOP) ==========
if (localStorage.getItem('isLoggedIn') !== 'true') {
    window.location.href = '/';
}

function logout() {
    localStorage.removeItem('isLoggedIn');
    localStorage.removeItem('user');
    window.location.href = '/';
}
// ================================================
```

## Step 2: Find your navbar section and add this logout button

Find this line in your navbar:
```html
<div class="hidden md:flex items-center gap-2 text-sm">
    <span class="px-3 py-1 bg-blue-500/20 text-blue-400 rounded-full text-xs font-medium">
        💡 Critical Thinking Tool
    </span>
</div>
```

And replace it with:
```html
<div class="hidden md:flex items-center gap-2 text-sm">
    <span class="px-3 py-1 bg-blue-500/20 text-blue-400 rounded-full text-xs font-medium">
        💡 Critical Thinking Tool
    </span>
    <button onclick="logout()" class="px-4 py-2 bg-red-500/20 text-red-400 rounded-lg text-sm hover:bg-red-500/30 ml-4">
        <i class="fas fa-sign-out-alt mr-2"></i> Logout
    </button>
</div>
```

That's it! Your index.html is now updated with login checks and logout functionality.
