# Database Schema

For Sprint 1, the MVP database schema includes the following relational tables:

## Category

- id (Primary Key)
- name

## Product

- id (Primary Key)
- name
- description
- price
- image_url
- available
- category_id (Foreign Key to Category)

## Relationship

One Category can have many Products.
Each Product belongs to one Category.

This schema supports the MVP menu and product detail pages and can later be extended with Order and OrderItem tables.
