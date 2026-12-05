export interface Feature {
  id: string;
  name: string;
  description: string;
  icon: string;
  route: string;
}

export interface Role {
  id: string;
  name: string;
  features: string[];
  permissions: string[];
}
