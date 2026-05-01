// Floating Chatbot
class Chatbot {
    constructor() {
        this.isOpen = false;
        this.sessionId = this.getOrCreateSessionId();
        this.messages = [];
        this.lastMessageId = 0;
        this.init();
    }

    getOrCreateSessionId() {
        let sessionId = localStorage.getItem('chatbot_session_id');
        if (!sessionId) {
            sessionId = 'session_' + Date.now() + '_' + Math.random().toString(36).substr(2, 9);
            localStorage.setItem('chatbot_session_id', sessionId);
        }
        return sessionId;
    }

    init() {
        this.createWidget();
        this.attachEventListeners();
        this.loadConversation();
        this.startPolling();
    }

    createWidget() {
        const widget = document.createElement('div');
        widget.className = 'chatbot-container';
        widget.innerHTML = `
            <div class="chatbot-window" id="chatbotWindow">
                <div class="chatbot-header">
                    <div class="chatbot-header-avatar">
                        <img src="/static/img/favicon.jpg" alt="HM" />
                    </div>
                    <div class="chatbot-header-info">
                        <h3>House of Marley</h3>
                        <p>We typically reply in a few minutes</p>
                    </div>
                </div>
                <div class="chatbot-messages" id="chatbotMessages">
                    <div class="chatbot-welcome">
                        <h4>Welcome to House of Marley!</h4>
                        <p>How can we help you today?</p>
                    </div>
                </div>
                <div class="chatbot-input-area">
                    <input 
                        type="text" 
                        class="chatbot-input" 
                        id="chatbotInput" 
                        placeholder="Type your message..."
                        maxlength="500"
                    >
                    <button class="chatbot-send-btn" id="chatbotSend">
                        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round">
                            <line x1="22" y1="2" x2="11" y2="13"></line>
                            <polygon points="22 2 15 22 11 13 2 9 22 2"></polygon>
                        </svg>
                    </button>
                </div>
            </div>
            <button class="chatbot-button" id="chatbotToggle">
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round">
                    <path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"></path>
                </svg>
            </button>
        `;
        document.body.appendChild(widget);
    }

    attachEventListeners() {
        const toggleBtn = document.getElementById('chatbotToggle');
        const sendBtn = document.getElementById('chatbotSend');
        const input = document.getElementById('chatbotInput');
        const window = document.getElementById('chatbotWindow');

        toggleBtn.addEventListener('click', () => this.toggle());
        sendBtn.addEventListener('click', () => this.sendMessage());
        input.addEventListener('keypress', (e) => {
            if (e.key === 'Enter') this.sendMessage();
        });
    }

    toggle() {
        this.isOpen = !this.isOpen;
        const window = document.getElementById('chatbotWindow');
        const toggleBtn = document.getElementById('chatbotToggle');
        
        window.classList.toggle('active');
        toggleBtn.classList.toggle('active');

        if (this.isOpen) {
            document.getElementById('chatbotInput').focus();
            this.scrollToBottom();
            this.markMessagesAsRead();
        }
    }

    async loadConversation() {
        try {
            const response = await fetch(`/api/chat/messages/?session_id=${this.sessionId}`);
            const data = await response.json();
            
            if (data.messages && data.messages.length > 0) {
                const messagesContainer = document.getElementById('chatbotMessages');
                messagesContainer.innerHTML = '';
                
                data.messages.forEach(msg => {
                    this.addMessageToUI(msg.message, msg.is_from_admin, false);
                    // Track the last message ID
                    if (msg.id > this.lastMessageId) {
                        this.lastMessageId = msg.id;
                    }
                });
                
                this.scrollToBottom();
            }
        } catch (error) {
            console.error('Error loading conversation:', error);
        }
    }

    async sendMessage() {
        const input = document.getElementById('chatbotInput');
        const message = input.value.trim();
        
        if (!message) return;

        // Add user message to UI immediately
        this.addMessageToUI(message, false, true);
        input.value = '';

        // Check for automatic bot response first
        const botResponse = this.getAutomaticResponse(message);

        // Send user message to server (for admin to see in panel)
        try {
            await fetch('/api/chat/send/', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': this.getCookie('csrftoken')
                },
                body: JSON.stringify({
                    session_id: this.sessionId,
                    message: message
                })
            });
        } catch (error) {
            console.error('Error sending message:', error);
        }
        
        // If there's a bot response, show it and save it
        if (botResponse) {
            // Add bot response to UI immediately
            this.addMessageToUI(botResponse, true, true);
            
            // Save bot response to database and update lastMessageId to prevent duplicate
            try {
                const response = await fetch('/api/chat/send/', {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json',
                        'X-CSRFToken': this.getCookie('csrftoken')
                    },
                    body: JSON.stringify({
                        session_id: this.sessionId,
                        message: botResponse,
                        is_from_admin: true
                    })
                });
                
                // Reload messages to get the correct lastMessageId
                const messagesResponse = await fetch(`/api/chat/messages/?session_id=${this.sessionId}`);
                const data = await messagesResponse.json();
                if (data.messages && data.messages.length > 0) {
                    // Update lastMessageId to the latest message
                    const lastMsg = data.messages[data.messages.length - 1];
                    this.lastMessageId = lastMsg.id;
                }
            } catch (error) {
                console.error('Error saving bot response:', error);
            }
        }
    }

    getAutomaticResponse(message) {
        const msg = message.toLowerCase();
        
        // Greetings
        if (msg.match(/^(hi|hello|hey|good morning|good afternoon|good evening|sup|yo)/i)) {
            return "Hi! Welcome to House of Marley Garden Resort! 😊 Looking to book a facility? <a href='/reserve/' style='color:#7c3aed;font-weight:600;text-decoration:underline'>Check Availability</a> to see what's open for your dates!";
        }
        
        // Hours/Schedule
        if (msg.includes('hour') || msg.includes('open') || msg.includes('close') || msg.includes('schedule') || msg.includes('time')) {
            return "We're open daily from 8:00 AM to 8:00 PM! Ready to book? <a href='/reserve/' style='color:#7c3aed;font-weight:600;text-decoration:underline'>Check Availability</a> to reserve your spot!";
        }
        
        // Location/Address
        if (msg.includes('location') || msg.includes('address') || msg.includes('where') || msg.includes('direction')) {
            return "We're at House of Marley Garden Resort & Leisure! Check the map on our website for exact location. Want to book? <a href='/reserve/' style='color:#7c3aed;font-weight:600;text-decoration:underline'>Check Availability</a> now!";
        }
        
        // Contact
        if (msg.includes('contact') || msg.includes('phone') || msg.includes('call') || msg.includes('number') || msg.includes('reach')) {
            return "Call us at <strong>09399021473</strong> for quick assistance! 📞 Or book directly: <a href='/reserve/' style='color:#7c3aed;font-weight:600;text-decoration:underline'>Check Availability</a>";
        }
        
        // Pricing
        if (msg.includes('price') || msg.includes('cost') || msg.includes('rate') || msg.includes('how much') || msg.includes('expensive') || msg.includes('cheap') || msg.includes('afford')) {
            return "Prices vary by facility type! <a href='/reserve/' style='color:#7c3aed;font-weight:600;text-decoration:underline'>Check Availability</a> to see all our facilities with prices, photos, and details. You can compare and choose what fits your budget!";
        }
        
        // Booking/Reservation
        if (msg.includes('book') || msg.includes('reserve') || msg.includes('reservation') || msg.includes('available')) {
            return "Great! <a href='/reserve/' style='color:#7c3aed;font-weight:600;text-decoration:underline'>Click here to Check Availability</a> - Pick your dates, choose your facility, and book instantly! It's that easy! 🎉";
        }
        
        // Facilities/Rooms - DIRECT ACTION
        if (msg.includes('room') || msg.includes('facility') || msg.includes('cottage') || msg.includes('kubo') || msg.includes('gazebo') || msg.includes('accommodation') || msg.includes('what do you have') || msg.includes('options')) {
            return "We have cottages, kubos, gazebos, hotel rooms, and karaoke rooms! 🏡 <a href='/reserve/' style='color:#7c3aed;font-weight:600;text-decoration:underline'>Check Availability</a> to see photos, prices, and book your favorite facility right away!";
        }
        
        // Amenities
        if (msg.includes('amenity') || msg.includes('amenities') || msg.includes('pool') || msg.includes('wifi') || msg.includes('parking') || msg.includes('feature') || msg.includes('include')) {
            return "Swimming pools, free WiFi, parking, and more! Each facility has different amenities. <a href='/reserve/' style='color:#7c3aed;font-weight:600;text-decoration:underline'>Check Availability</a> to see full details and book!";
        }
        
        // Payment
        if (msg.includes('payment') || msg.includes('pay') || msg.includes('gcash') || msg.includes('cash') || msg.includes('card')) {
            return "Pay with cash on arrival or online via GCash/Card! You can pay 30% now or full amount - your choice! 💳 <a href='/reserve/' style='color:#7c3aed;font-weight:600;text-decoration:underline'>Check Availability</a> to start booking!";
        }
        
        // Cancellation
        if (msg.includes('cancel') || msg.includes('refund') || msg.includes('policy') || msg.includes('change')) {
            return "Check our cancellation policy during booking. Need to cancel? Call <strong>09399021473</strong>. Ready to book? <a href='/reserve/' style='color:#7c3aed;font-weight:600;text-decoration:underline'>Check Availability</a> now!";
        }
        
        // Capacity/Guests
        if (msg.includes('capacity') || msg.includes('guest') || msg.includes('people') || msg.includes('person') || msg.includes('group') || msg.includes('family') || msg.includes('how many')) {
            return "We accommodate all group sizes! Cottages for families, rooms for couples. <a href='/reserve/' style='color:#7c3aed;font-weight:600;text-decoration:underline'>Check Availability</a> to see capacity for each facility and book!";
        }
        
        // Food/Restaurant
        if (msg.includes('food') || msg.includes('restaurant') || msg.includes('eat') || msg.includes('meal') || msg.includes('breakfast') || msg.includes('lunch') || msg.includes('dinner')) {
            return "For food and dining options, call <strong>09399021473</strong>! Meanwhile, secure your booking: <a href='/reserve/' style='color:#7c3aed;font-weight:600;text-decoration:underline'>Check Availability</a>";
        }
        
        // Events/Parties
        if (msg.includes('event') || msg.includes('party') || msg.includes('birthday') || msg.includes('wedding') || msg.includes('celebration')) {
            return "Perfect for events! Call <strong>09399021473</strong> to discuss your celebration. Want to check facility availability first? <a href='/reserve/' style='color:#7c3aed;font-weight:600;text-decoration:underline'>Click here</a>";
        }
        
        // Swimming/Activities
        if (msg.includes('swim') || msg.includes('activity') || msg.includes('activities') || msg.includes('fun') || msg.includes('do')) {
            return "Swimming pools and recreational areas await! Ready to dive in? <a href='/reserve/' style='color:#7c3aed;font-weight:600;text-decoration:underline'>Check Availability</a> to book your perfect day!";
        }
        
        // Availability check
        if (msg.includes('available') || msg.includes('free') || msg.includes('vacant') || msg.includes('check')) {
            return "<a href='/reserve/' style='color:#7c3aed;font-weight:600;text-decoration:underline'>Click here to Check Availability</a> - Enter your dates and see all available facilities instantly. Book in just a few clicks!";
        }
        
        // When/Date questions
        if (msg.includes('when') || msg.includes('date') || msg.includes('tomorrow') || msg.includes('weekend') || msg.includes('next week')) {
            return "<a href='/reserve/' style='color:#7c3aed;font-weight:600;text-decoration:underline'>Check Availability</a> and enter your preferred dates! You'll see exactly what's available and can book right away!";
        }
        
        // Rooms page
        if (msg.includes('see') || msg.includes('show') || msg.includes('view') || msg.includes('photo') || msg.includes('picture')) {
            return "Check out our facilities! <a href='/rooms/' style='color:#7c3aed;font-weight:600;text-decoration:underline'>View All Rooms</a> to see photos and details, then <a href='/reserve/' style='color:#7c3aed;font-weight:600;text-decoration:underline'>Check Availability</a> to book!";
        }
        
        // Thank you
        if (msg.match(/thank/i) || msg.match(/thanks/i)) {
            return "You're welcome! 😊 Don't forget to <a href='/reserve/' style='color:#7c3aed;font-weight:600;text-decoration:underline'>Check Availability</a> to book your visit!";
        }
        
        // Goodbye
        if (msg.match(/bye|goodbye|see you|later/i)) {
            return "Thanks for chatting! <a href='/reserve/' style='color:#7c3aed;font-weight:600;text-decoration:underline'>Check Availability</a> to book before you go! See you soon! 👋";
        }
        
        // Yes/Positive responses
        if (msg.match(/^(yes|yeah|yep|sure|ok|okay|sounds good)/i)) {
            return "Awesome! <a href='/reserve/' style='color:#7c3aed;font-weight:600;text-decoration:underline'>Check Availability</a> to get started with your booking!";
        }
        
        // No/Negative responses
        if (msg.match(/^(no|nope|not really|nah)/i)) {
            return "No problem! If you change your mind, just <a href='/reserve/' style='color:#7c3aed;font-weight:600;text-decoration:underline'>Check Availability</a> anytime. How else can I help?";
        }
        
        // Default response - ALWAYS DIRECT TO ACTION
        if (msg.length > 5) {
            return "I'm here to help! For detailed info, call <strong>09399021473</strong>. Ready to book? <a href='/reserve/' style='color:#7c3aed;font-weight:600;text-decoration:underline'>Check Availability</a> to see all facilities and reserve your spot! 🎯";
        }
        
        return null;
    }

    showTypingIndicator() {
        const messagesContainer = document.getElementById('chatbotMessages');
        const typingDiv = document.createElement('div');
        typingDiv.className = 'chatbot-message admin';
        typingDiv.id = 'typingIndicator';
        typingDiv.innerHTML = `
            <div class="chatbot-message-avatar">A</div>
            <div class="chatbot-message-content">
                <div class="chatbot-typing">
                    <span></span>
                    <span></span>
                    <span></span>
                </div>
            </div>
        `;
        messagesContainer.appendChild(typingDiv);
        this.scrollToBottom();
    }

    hideTypingIndicator() {
        const typingIndicator = document.getElementById('typingIndicator');
        if (typingIndicator) {
            typingIndicator.remove();
        }
    }

    addMessageToUI(message, isFromAdmin, animate = true) {
        const messagesContainer = document.getElementById('chatbotMessages');
        
        // Remove welcome message if exists
        const welcome = messagesContainer.querySelector('.chatbot-welcome');
        if (welcome) welcome.remove();

        const messageDiv = document.createElement('div');
        messageDiv.className = `chatbot-message ${isFromAdmin ? 'admin' : 'user'}`;
        
        const now = new Date();
        const timeStr = now.toLocaleTimeString('en-US', { hour: 'numeric', minute: '2-digit' });
        
        // Get first letter for avatar
        const avatarText = isFromAdmin ? 'A' : 'U';
        
        // For bot/admin responses, allow HTML. For user messages, escape for security.
        const messageContent = isFromAdmin ? message : this.escapeHtml(message);
        
        messageDiv.innerHTML = `
            <div class="chatbot-message-avatar">${avatarText}</div>
            <div class="chatbot-message-content">
                <div class="chatbot-message-bubble">${messageContent}</div>
                <div class="chatbot-message-time">${timeStr}</div>
            </div>
        `;

        messagesContainer.appendChild(messageDiv);
        this.scrollToBottom();
    }

    async startPolling() {
        // Poll for new messages every 3 seconds
        setInterval(async () => {
            try {
                const response = await fetch(`/api/chat/poll/?session_id=${this.sessionId}&last_id=${this.lastMessageId}`);
                const data = await response.json();
                
                if (data.new_messages && data.new_messages.length > 0) {
                    data.new_messages.forEach(msg => {
                        // Only show admin messages from polling (not bot responses)
                        if (msg.is_from_admin) {
                            this.addMessageToUI(msg.message, true, true);
                            this.lastMessageId = msg.id;
                        }
                    });
                    
                    // Show notification if chat is closed
                    if (!this.isOpen) {
                        this.showUnreadBadge(data.unread_count);
                    } else {
                        this.markMessagesAsRead();
                    }
                }
            } catch (error) {
                console.error('Error polling messages:', error);
            }
        }, 3000);
    }

    showUnreadBadge(count) {
        const toggleBtn = document.getElementById('chatbotToggle');
        let badge = toggleBtn.querySelector('.chatbot-unread-badge');
        
        if (!badge) {
            badge = document.createElement('span');
            badge.className = 'chatbot-unread-badge';
            toggleBtn.appendChild(badge);
        }
        
        badge.textContent = count;
    }

    async markMessagesAsRead() {
        try {
            await fetch('/api/chat/mark-read/', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': this.getCookie('csrftoken')
                },
                body: JSON.stringify({
                    session_id: this.sessionId
                })
            });
            
            // Remove badge
            const badge = document.querySelector('.chatbot-unread-badge');
            if (badge) badge.remove();
        } catch (error) {
            console.error('Error marking messages as read:', error);
        }
    }

    scrollToBottom() {
        const messagesContainer = document.getElementById('chatbotMessages');
        messagesContainer.scrollTop = messagesContainer.scrollHeight;
    }

    escapeHtml(text) {
        const div = document.createElement('div');
        div.textContent = text;
        return div.innerHTML;
    }

    getCookie(name) {
        let cookieValue = null;
        if (document.cookie && document.cookie !== '') {
            const cookies = document.cookie.split(';');
            for (let i = 0; i < cookies.length; i++) {
                const cookie = cookies[i].trim();
                if (cookie.substring(0, name.length + 1) === (name + '=')) {
                    cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
                    break;
                }
            }
        }
        return cookieValue;
    }
}

// Initialize chatbot when DOM is ready
document.addEventListener('DOMContentLoaded', () => {
    new Chatbot();
});
