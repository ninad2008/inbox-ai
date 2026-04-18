import React, { useState, useEffect } from 'react';
import api from '../services/api';

const EmailList = () => {
    const [emails, setEmails] = useState([]);
    const [page, setPage] = useState(1);
    const [loading, setLoading] = useState(false);
    
    // Only load a few at a time
    const PAGE_SIZE = 10;

    const loadEmails = async (currentPage) => {
        setLoading(true);
        try {
            // Backend needs to support ?skip=0&limit=10 logic
            const response = await api.get(`/emails?limit=${PAGE_SIZE}&skip=${(currentPage-1)*PAGE_SIZE}`);
            // If appending: setEmails(prev => [...prev, response.data]);
            // If replacing:
            setEmails(response.data.emails);
        } catch (err) {
            console.error("Load failed", err);
        }
        setLoading(false);
    };

    useEffect(() => {
        loadEmails(page);
    }, [page]);

    return (
        <div>
            {emails.map(email => (
                <div key={email.id} className="card">
                    {/* Render email content */}
                    <h3>{email.subject}</h3>
                    <p>{email.body.substring(0, 100)}...</p>
                    {email.processed ? (
                        <div className="ai-badge">
                            {email.category} - Urgency: {email.urgency}
                        </div>
                    ) : (
                        <button>Analyze</button>
                    )}
                </div>
            ))}
            
            <div className="pagination">
                <button disabled={page === 1} onClick={() => setPage(p => p - 1)}>Previous</button>
                <span>Page {page}</span>
                <button onClick={() => setPage(p => p + 1)}>Next</button>
            </div>
        </div>
    );
};

export default EmailList;