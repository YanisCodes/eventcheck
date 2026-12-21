import { Link } from 'react-router-dom';

export default function NotFound() {
  return (
    <section>
      <h1 className="text-3xl font-bold">Page introuvable</h1>
      <Link to="/" className="mt-3 inline-block text-indigo-600 underline">
        Retour à l’accueil
      </Link>
    </section>
  );
}
