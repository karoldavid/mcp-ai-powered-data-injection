-- Task Manager Database Schema
-- This script creates the tasks table and sample data

CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- Create tasks table
CREATE TABLE tasks (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    title VARCHAR(255) NOT NULL,
    description TEXT,
    status VARCHAR(50) NOT NULL DEFAULT 'pending',
    priority VARCHAR(20) DEFAULT 'medium',
    due_date TIMESTAMP WITH TIME ZONE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    assigned_to VARCHAR(100),
    tags TEXT[]
);

-- Add constraints
ALTER TABLE tasks ADD CONSTRAINT check_status 
    CHECK (status IN ('pending', 'in_progress', 'completed', 'cancelled', 'on_hold'));

ALTER TABLE tasks ADD CONSTRAINT check_priority 
    CHECK (priority IN ('low', 'medium', 'high', 'urgent'));

-- Create indexes for better performance
CREATE INDEX idx_tasks_status ON tasks(status);
CREATE INDEX idx_tasks_due_date ON tasks(due_date);
CREATE INDEX idx_tasks_assigned_to ON tasks(assigned_to);
CREATE INDEX idx_tasks_created_at ON tasks(created_at);

-- Insert some initial test data for Hackathon Organization
INSERT INTO tasks (title, description, status, priority, due_date, assigned_to, tags) VALUES
    ('Reserve venue and facilities', 'Book main auditorium and 5 breakout rooms for 48-hour hackathon', 'completed', 'urgent', '2024-01-15 10:00:00+00', 'alex.coordinator', ARRAY['venue', 'logistics', 'booking']),
    ('Setup development environment', 'Configure WiFi, power outlets, and provide API access tokens', 'in_progress', 'high', '2024-01-20 15:30:00+00', 'tech.lead', ARRAY['infrastructure', 'wifi', 'apis']),
    ('Recruit judges and mentors', 'Confirm 8 industry experts as judges and 15 senior devs as mentors', 'pending', 'high', '2024-01-25 12:00:00+00', 'sarah.partnerships', ARRAY['judges', 'mentors', 'recruiting']),
    ('Launch registration platform', 'Deploy registration system and announce on social media', 'pending', 'medium', '2024-02-01 09:00:00+00', 'marketing.team', ARRAY['registration', 'marketing', 'social']),
    ('Prepare swag and prizes', 'Order t-shirts, stickers, and setup prize categories ($10k total)', 'pending', 'low', '2024-02-10 16:00:00+00', 'sponsor.manager', ARRAY['swag', 'prizes', 'sponsors']);

-- Create a function to update the updated_at timestamp
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ language 'plpgsql';

-- Create trigger to automatically update updated_at
CREATE TRIGGER update_tasks_updated_at 
    BEFORE UPDATE ON tasks 
    FOR EACH ROW 
    EXECUTE FUNCTION update_updated_at_column();