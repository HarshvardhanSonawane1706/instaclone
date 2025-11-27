// Like functionality
document.addEventListener('DOMContentLoaded', function() {
    const likeButtons = document.querySelectorAll('.like-btn');
    
    likeButtons.forEach(button => {
        button.addEventListener('click', function() {
            const postId = this.dataset.postId;
            likePost(postId, this);
        });
    });
});

async function likePost(postId, button) {
    try {
        const response = await fetch(`/like/${postId}`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            }
        });
        
        const data = await response.json();
        
        if (response.ok) {
            const likeCount = button.querySelector('.like-count');
            likeCount.textContent = data.likes_count;
            
            if (data.liked) {
                button.classList.add('liked');
            } else {
                button.classList.remove('liked');
            }
        }
    } catch (error) {
        console.error('Error liking post:', error);
    }
}

// Comment functionality
async function addComment(postId) {
    const input = document.getElementById(`comment-input-${postId}`);
    const content = input.value.trim();
    
    if (!content) return;
    
    try {
        const response = await fetch(`/comment/${postId}`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({ content: content })
        });
        
        const data = await response.json();
        
        if (data.success) {
            input.value = '';
            const commentsContainer = document.getElementById(`comments-${postId}`);
            const newComment = document.createElement('div');
            newComment.className = 'comment';
            newComment.innerHTML = `<strong>${data.comment.username}</strong> ${data.comment.content}`;
            commentsContainer.insertBefore(newComment, commentsContainer.lastElementChild);
        }
    } catch (error) {
        console.error('Error adding comment:', error);
    }
}

function toggleComment(postId) {
    const commentsContainer = document.getElementById(`comments-${postId}`);
    commentsContainer.style.display = commentsContainer.style.display === 'none' ? 'block' : 'none';
}

// Enter key to submit comment
document.addEventListener('DOMContentLoaded', function() {
    const commentInputs = document.querySelectorAll('.comment-input');
    
    commentInputs.forEach(input => {
        input.addEventListener('keypress', function(e) {
            if (e.key === 'Enter') {
                const postId = this.id.split('-')[2];
                addComment(postId);
            }
        });
    });
});