-- Enable UUID extension
create extension if not exists "uuid-ossp";

-- Books Table: Stores the main metadata for a book project.
create table if not exists books (
    id uuid default uuid_generate_v4() primary key,
    title text not null,
    status text default 'planning', -- planning, outline_generated, writing, completed
    created_at timestamp with time zone default timezone('utc'::text, now()) not null,
    updated_at timestamp with time zone default timezone('utc'::text, now()) not null
);

-- Outlines Table: Stores the generated outline and user notes.
create table if not exists outlines (
    id uuid default uuid_generate_v4() primary key,
    book_id uuid references books(id) not null,
    content text, -- The JSON or text representation of the outline
    notes_before text, -- Input notes from the user to guide generation
    notes_after text, -- Feedback notes from the user after generation
    status text default 'review_needed', -- review_needed, approved, needs_regenerating
    created_at timestamp with time zone default timezone('utc'::text, now()) not null
);

-- Chapters Table: Stores individual chapter content and context.
create table if not exists chapters (
    id uuid default uuid_generate_v4() primary key,
    book_id uuid references books(id) not null,
    chapter_number integer not null,
    title text not null,
    content text,
    summary text, -- condensed summary for context
    notes text, -- user feedback for this specific chapter
    status text default 'pending', -- pending, generated, review_needed, approved
    created_at timestamp with time zone default timezone('utc'::text, now()) not null,
    unique(book_id, chapter_number)
);

-- Logs Table: (Optional) For tracking system events
create table if not exists logs (
    id uuid default uuid_generate_v4() primary key,
    book_id uuid references books(id),
    event_type text not null,
    message text,
    created_at timestamp with time zone default timezone('utc'::text, now()) not null
);
